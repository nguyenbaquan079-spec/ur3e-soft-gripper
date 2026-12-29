#!/usr/bin/env python3
"""Move the UR3e tool toward an RViz marker while the mouse is held."""

from math import atan2, cos, degrees, dist, isfinite, radians, sin, sqrt
from time import monotonic

from geometry_msgs.msg import Point, Pose, Quaternion, TwistStamped
from interactive_markers.interactive_marker_server import InteractiveMarkerServer
import rclpy
from rclpy.node import Node
from rclpy.time import Time
from std_msgs.msg import Int8
from tf2_ros import Buffer, TransformException, TransformListener
from visualization_msgs.msg import InteractiveMarker, InteractiveMarkerControl, InteractiveMarkerFeedback


FRAME = "base_link"
TOOL = "tool0"
MARKER = "tool_goal"
MAX_DISTANCE = 0.08
MAX_ROTATION = radians(10)
FEEDBACK_TIMEOUT = 0.5
HALTED_STATUS = {2, 4, 5}


def xyz(vector):
    return vector.x, vector.y, vector.z


def multiply(left, right):
    x, y, z, w = left.x, left.y, left.z, left.w
    a, b, c, d = right.x, right.y, right.z, right.w
    return Quaternion(x=w * a + x * d + y * c - z * b,
                      y=w * b - x * c + y * d + z * a,
                      z=w * c + x * b - y * a + z * d,
                      w=w * d - x * a - y * b - z * c)


def rotation_error(target, current):
    """Shortest target rotation from current, expressed in the base frame."""
    inverse = Quaternion(x=-current.x, y=-current.y, z=-current.z, w=current.w)
    relative = multiply(target, inverse)
    ex, ey, ez, ew = relative.x, relative.y, relative.z, relative.w
    if ew < 0:
        ex, ey, ez, ew = -ex, -ey, -ez, -ew
    norm = sqrt(ex * ex + ey * ey + ez * ez)
    factor = 2 * atan2(norm, ew) / norm if norm > 1e-9 else 0.0
    return ex * factor, ey * factor, ez * factor


def bounded_velocity(error, gain, limit, deadband):
    norm = dist(error, (0.0, 0.0, 0.0))
    factor = min(gain, limit / norm) if norm > deadband else 0.0
    return tuple(component * factor for component in error)


def valid_pose(pose):
    q = pose.orientation
    return (
        all(isfinite(value) for value in (*xyz(pose.position), q.x, q.y, q.z, q.w))
        and abs(dist((q.x, q.y, q.z, q.w), (0, 0, 0, 0)) - 1) < 0.05
    )


def drag_target(pose, anchor, origin, control):
    """Apply the mouse displacement to the live pose at the start of the drag."""
    target = Pose(
        position=Point(x=origin.position.x, y=origin.position.y, z=origin.position.z),
        orientation=origin.orientation,
    )
    if control.startswith("move_"):
        offset = tuple(end - start for end, start in zip(xyz(pose.position), xyz(anchor.position)))
        translation = bounded_velocity(offset, 1.0, MAX_DISTANCE, 0.0)
        target.position.x, target.position.y, target.position.z = (
            start + step for start, step in zip(xyz(origin.position), translation)
        )
    else:
        rotation = rotation_error(pose.orientation, anchor.orientation)
        step = bounded_velocity(rotation, 1.0, MAX_ROTATION, 0.0)
        angle = dist(step, (0.0, 0.0, 0.0))
        if angle > 1e-9:
            x, y, z = (component * sin(angle / 2) / angle for component in step)
            target.orientation = multiply(Quaternion(x=x, y=y, z=z, w=cos(angle / 2)), origin.orientation)
    return target


class DragServo(Node):
    def __init__(self):
        super().__init__("rviz_drag_servo")
        self.buffer = Buffer()
        self.listener = TransformListener(self.buffer, self)
        self.server = InteractiveMarkerServer(self, "/ur3e_drag")
        self.publisher = self.create_publisher(TwistStamped, "/servo_node/delta_twist_cmds", 1)
        self.create_subscription(Int8, "/servo_node/status", self.on_status, 1)
        self.create_timer(0.02, self.update)
        self.current = None
        self.marker_pose = None
        self.origin = None
        self.anchor = None
        self.drag_control = None
        self.target = None
        self.client = None
        self.last_feedback = 0.0
        self.halted = False
        self.motion_seen = False

    def add_marker(self, pose):
        marker = InteractiveMarker()
        marker.header.frame_id = FRAME
        marker.name = MARKER
        marker.description = f"UR3e | Hold and drag | {MAX_DISTANCE * 1000:.0f} mm / 10 deg"
        marker.pose = pose
        marker.scale = 0.12
        half = sqrt(0.5)
        for axis, orientation in (
            ("x", Quaternion(w=1.0)),
            ("y", Quaternion(z=half, w=half)),
            ("z", Quaternion(y=-half, w=half)),
        ):
            for mode, action in ((InteractiveMarkerControl.MOVE_AXIS, "move"),
                                 (InteractiveMarkerControl.ROTATE_AXIS, "rotate")):
                control = InteractiveMarkerControl()
                control.name = f"{action}_{axis}"
                control.interaction_mode = mode
                control.orientation_mode = InteractiveMarkerControl.FIXED
                control.orientation = orientation
                marker.controls.append(control)
        self.server.insert(marker, feedback_callback=self.feedback)
        self.server.applyChanges()
        self.marker_pose = pose

    def feedback(self, event):
        if (event.event_type == InteractiveMarkerFeedback.MOUSE_UP
                and self.client is not None and event.client_id == self.client):
            self.stop_drag()
            return
        if event.header.frame_id != FRAME:
            return
        if event.event_type == InteractiveMarkerFeedback.MOUSE_DOWN:
            if (self.client is None and self.current is not None and not self.halted
                    and event.control_name.startswith(("move_", "rotate_")) and valid_pose(event.pose)):
                self.client = event.client_id
                self.origin = self.current
                self.anchor = event.pose
                self.drag_control = event.control_name
                self.target = None
                self.last_feedback = monotonic()
                self.motion_seen = False
            return
        if self.client is None or event.client_id != self.client:
            return
        if event.event_type == InteractiveMarkerFeedback.KEEP_ALIVE:
            self.last_feedback = monotonic()
        elif event.event_type == InteractiveMarkerFeedback.POSE_UPDATE:
            if not valid_pose(event.pose):
                self.stop_drag()
                self.get_logger().warn("RViz supplied an invalid pose. Release the marker and try again.")
                return
            self.target = drag_target(event.pose, self.anchor, self.origin, self.drag_control)
            self.last_feedback = monotonic()

    def on_status(self, message):
        self.halted = message.data in HALTED_STATUS
        if self.halted:
            self.stop_drag()

    def twist(self, linear=(0.0, 0.0, 0.0), angular=(0.0, 0.0, 0.0)):
        message = TwistStamped()
        message.header.frame_id = FRAME
        message.header.stamp = self.get_clock().now().to_msg()
        message.twist.linear.x, message.twist.linear.y, message.twist.linear.z = linear
        message.twist.angular.x, message.twist.angular.y, message.twist.angular.z = angular
        self.publisher.publish(message)

    def stop_drag(self):
        if self.client is not None:
            self.twist()
            if self.current is not None:
                distance = dist(xyz(self.current.position), xyz(self.origin.position))
                self.get_logger().info(f"Drag ended: measured tool displacement {distance * 1000:.1f} mm")
            self.client = None
            self.target = None
            self.marker_pose = None

    def update(self):
        try:
            tf = self.buffer.lookup_transform(FRAME, TOOL, Time())
        except TransformException:
            self.current = None
            self.stop_drag()
            return
        age = self.get_clock().now() - Time.from_msg(tf.header.stamp)
        if not 0 <= age.nanoseconds <= 250_000_000:
            self.current = None
            self.stop_drag()
            return
        pose = Pose(orientation=tf.transform.rotation)
        pose.position.x, pose.position.y, pose.position.z = xyz(tf.transform.translation)
        self.current = pose

        if self.client is not None and monotonic() - self.last_feedback > FEEDBACK_TIMEOUT:
            self.stop_drag()
        if self.client is None:
            if self.marker_pose is None:
                self.add_marker(pose)
            elif (dist(xyz(pose.position), xyz(self.marker_pose.position)) > 0.001
                  or dist(rotation_error(pose.orientation, self.marker_pose.orientation), (0, 0, 0)) > 0.01):
                self.server.setPose(MARKER, pose)
                self.server.applyChanges()
                self.marker_pose = pose
            return
        if self.target is not None:
            displacement = dist(xyz(pose.position), xyz(self.origin.position))
            angle = dist(rotation_error(pose.orientation, self.origin.orientation), (0, 0, 0))
            if not self.motion_seen and (displacement >= 0.001 or angle >= 0.01):
                self.motion_seen = True
                self.get_logger().info(
                    f"Tool moved during drag: {displacement * 1000:.1f} mm, {degrees(angle):.1f} deg"
                )
            delta = tuple(goal - actual for goal, actual in zip(xyz(self.target.position), xyz(pose.position)))
            turn = rotation_error(self.target.orientation, pose.orientation)
            self.twist(bounded_velocity(delta, 1.5, 0.015, 0.001),
                       bounded_velocity(turn, 1.5, 0.08, 0.01))


def main():
    rclpy.init()
    node = DragServo()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()

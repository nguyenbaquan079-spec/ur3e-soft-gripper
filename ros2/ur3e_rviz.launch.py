"""Run MoveIt and RViz with the calibration extracted from this UR3e."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
import xacro
import yaml


def launch_setup(context):
    servo_enabled = LaunchConfiguration("launch_servo").perform(context) == "true"
    mock_hardware = LaunchConfiguration("mock_hardware").perform(context) == "true"
    calibration = Path(LaunchConfiguration("calibration").perform(context)).expanduser()
    if not calibration.is_file():
        raise FileNotFoundError(f"UR3e calibration file not found: {calibration}")

    description = Path(get_package_share_directory("ur_description"))
    moveit = Path(get_package_share_directory("ur_moveit_config"))
    config = moveit / "config"
    local = Path(__file__).resolve().parent
    urdf = xacro.process_file(
        str(description / "urdf" / "ur.urdf.xacro"),
        mappings={
            "name": "ur", "ur_type": "ur3e", "kinematics_params": str(calibration),
            "safety_limits": "true", "safety_pos_margin": "0.15", "safety_k_position": "20",
        },
    ).toxml()
    srdf = xacro.process_file(
        str(moveit / "srdf" / "ur.srdf.xacro"), mappings={"name": "ur"}
    ).toxml()
    model = {"robot_description": urdf, "robot_description_semantic": srdf}

    planning = yaml.safe_load((config / "ompl_planning.yaml").read_text())
    planning.update({
        "planning_plugin": "ompl_interface/OMPLPlanner",
        "request_adapters": " ".join((
            "default_planner_request_adapters/AddTimeOptimalParameterization",
            "default_planner_request_adapters/FixWorkspaceBounds",
            "default_planner_request_adapters/FixStartStateBounds",
            "default_planner_request_adapters/FixStartStateCollision",
            "default_planner_request_adapters/FixStartStatePathConstraints",
        )),
        "start_state_max_bounds_error": 0.1,
    })
    parameters = [
        model,
        {"move_group": planning},
        str(config / "kinematics.yaml"),
        {"robot_description_planning": yaml.safe_load((config / "joint_limits.yaml").read_text())},
    ]
    controller_config = yaml.safe_load((config / "controllers.yaml").read_text())
    if mock_hardware:
        controller_config["scaled_joint_trajectory_controller"]["default"] = False
        controller_config["joint_trajectory_controller"]["default"] = True
    controllers = {
        "moveit_simple_controller_manager": controller_config,
        "moveit_controller_manager": "moveit_simple_controller_manager/MoveItSimpleControllerManager",
        "moveit_manage_controllers": False,
        "trajectory_execution.allowed_start_tolerance": 0.01,
        "trajectory_execution.execution_duration_monitoring": False,
        "publish_robot_description_semantic": True,
        "publish_planning_scene": True,
        "publish_geometry_updates": True,
        "publish_state_updates": True,
        "publish_transforms_updates": True,
        "allow_trajectory_execution": not servo_enabled,
    }
    rviz_config = (local / "ur3e_servo.rviz" if servo_enabled
                   else moveit / "rviz" / "view_robot.rviz")
    nodes = []
    if mock_hardware:
        driver = Path(get_package_share_directory("ur_robot_driver"))
        nodes.extend([
            SetEnvironmentVariable("ROS_DOMAIN_ID", "37"),
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(str(driver / "launch" / "ur_control.launch.py")),
                launch_arguments={
                    "ur_type": "ur3e",
                    "robot_ip": "192.0.2.1",
                    "kinematics_params_file": str(calibration),
                    "description_file": str(local / "ur3e_mock.urdf.xacro"),
                    "use_fake_hardware": "true",
                    "initial_joint_controller": ("forward_position_controller" if servo_enabled
                                                 else "joint_trajectory_controller"),
                    "launch_rviz": "false",
                }.items(),
            ),
        ])
    nodes.extend([
        Node(package="moveit_ros_move_group", executable="move_group", output="screen",
             parameters=[*parameters, controllers]),
        Node(package="rviz2", executable="rviz2", name="rviz2_moveit", output="log",
             arguments=["-d", str(rviz_config)], parameters=parameters),
    ])
    if servo_enabled:
        servo = yaml.safe_load((config / "ur_servo.yaml").read_text())
        servo["robot_link_command_frame"] = "base_link"
        servo["check_collisions"] = True
        servo["monitored_planning_scene_topic"] = "/monitored_planning_scene"
        nodes.extend([
            Node(package="moveit_servo", executable="servo_node_main", name="servo_node",
                 output="screen", parameters=[model, {"moveit_servo": servo}]),
            Node(executable=str(local / "rviz_drag_servo.py"), output="screen"),
        ])
    return nodes


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            "calibration",
            default_value=str(Path.home() / "ur3e_calibration.yaml"),
            description="Kinematic calibration extracted from this UR3e",
        ),
        DeclareLaunchArgument("launch_servo", default_value="false", choices=["true", "false"]),
        DeclareLaunchArgument("mock_hardware", default_value="false", choices=["true", "false"]),
        OpaqueFunction(function=launch_setup),
    ])

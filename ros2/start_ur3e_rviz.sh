#!/usr/bin/env bash
set -eo pipefail

mode=${1:-servo}
case "$mode" in
    servo)
        launch_servo=true
        controller=forward_position_controller
        ;;
    moveit)
        launch_servo=false
        controller=scaled_joint_trajectory_controller
        ;;
    *)
        echo "Cách dùng: bash $0 [servo|moveit]" >&2
        exit 2
        ;;
esac

source /opt/ros/humble/setup.bash
set -u

workspace=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
calibration="$HOME/ur3e_calibration.yaml"
if [[ ! -s "$calibration" ]]; then
    echo "Thiếu tệp hiệu chuẩn $calibration" >&2
    exit 1
fi

logs=$(mktemp -d "${TMPDIR:-/tmp}/ur3e-real-rviz.XXXXXX")
export ROS_DOMAIN_ID=38
export ROS_LOG_DIR="$logs"
driver_pid=
rviz_pid=

cleanup() {
    local pid
    for pid in "$rviz_pid" "$driver_pid"; do
        if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
            kill -INT "$pid" 2>/dev/null || true
        fi
    done
    for pid in "$rviz_pid" "$driver_pid"; do
        if [[ -n "$pid" ]]; then
            wait "$pid" 2>/dev/null || true
        fi
    done
}

wait_for_driver() {
    local message=$1
    local deadline=$((SECONDS + $2))
    while kill -0 "$driver_pid" 2>/dev/null && kill -0 "$rviz_pid" 2>/dev/null; do
        if grep -Fq -- "$message" "$logs/driver.log"; then
            return 0
        fi
        if (( SECONDS >= deadline )); then
            break
        fi
        sleep 0.25
    done
    echo "Chưa nhận được dòng báo $message" >&2
    tail -n 16 "$logs/driver.log" >&2
    return 1
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "Log của phiên UR3e nằm tại $logs"
echo "Chế độ điều khiển: $mode"

ros2 launch ur_robot_driver ur_control.launch.py \
    ur_type:=ur3e robot_ip:=192.168.1.105 reverse_ip:=192.168.1.106 \
    kinematics_params_file:="$calibration" \
    activate_joint_controller:=false launch_rviz:=false \
    >"$logs/driver.log" 2>&1 &
driver_pid=$!

ros2 launch "$workspace/ros2/ur3e_rviz.launch.py" \
    calibration:="$calibration" launch_servo:="$launch_servo" \
    >"$logs/rviz.log" 2>&1 &
rviz_pid=$!

wait_for_driver 'Calibration checked successfully' 30
echo 'Driver đã nhận hiệu chuẩn. Giữ vùng làm việc trống, chọn Play from beginning trên UR3e.'
wait_for_driver 'Ready to receive control commands' 180

echo "UR3e đã kết nối ngược. Đang kích hoạt $controller."
if ! controller_reply=$(timeout --kill-after=3s 20s ros2 service call \
    /controller_manager/switch_controller controller_manager_msgs/srv/SwitchController \
    "{activate_controllers: [$controller], strictness: 2, activate_asap: true, timeout: {sec: 5}}" \
    2>&1); then
    printf '%s\n' "$controller_reply" | tee "$logs/controller.log" >&2
    echo "Không kích hoạt được $controller." >&2
    exit 1
fi
printf '%s\n' "$controller_reply" | tee "$logs/controller.log"
if [[ $controller_reply != *ok=True* ]]; then
    echo "Controller manager từ chối kích hoạt $controller." >&2
    exit 1
fi

if [[ $mode == servo ]]; then
    if ! reply=$(timeout --kill-after=3s 20s ros2 service call \
        /servo_node/start_servo std_srvs/srv/Trigger '{}' 2>&1); then
        printf '%s\n' "$reply" | tee "$logs/servo-start.log" >&2
        echo 'Không gọi được dịch vụ khởi động MoveIt Servo.' >&2
        exit 1
    fi
    printf '%s\n' "$reply" | tee "$logs/servo-start.log"
    if [[ $reply != *success=True* ]]; then
        echo "MoveIt Servo chưa khởi động. Xem $logs/rviz.log" >&2
        exit 1
    fi
    echo 'Servo đã sẵn sàng. Giữ và kéo tay nắm vài milimét trong RViz, sau đó thả chuột.'
else
    echo 'MoveIt đã sẵn sàng. Trong RViz, kéo tay nắm đích, bấm Plan rồi xem quỹ đạo.'
    echo 'Kiểm tra đường đi thực tế và vùng làm việc trước khi bấm Execute.'
fi

echo 'Khi xong, bấm Stop trên UR3e rồi nhấn Ctrl+C ở Terminal này.'
wait -n "$driver_pid" "$rviz_pid"

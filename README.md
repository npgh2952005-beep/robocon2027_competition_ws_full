# Mô phỏng Robocon 2027 và sensor fusion ROS 2

Workspace ROS 2/Gazebo cho mô phỏng hai robot Robocon 2027. Source gồm mô hình robot và sân, launch, controller, cấu hình SLAM/Nav2, EKF, bản đồ và node Python.

> **Trạng thái bàn giao:** source được lấy từ workspace nhóm và sắp theo cấu trúc ROS 2 chuẩn src/package. Một lần chạy trước đó trên máy nhóm đã cho thấy robot di chuyển và odometry EKF/LiDAR thay đổi. Chưa có CI hoặc build sạch trên máy mới cho commit bàn giao này.

## Mục lục

1. Tải source
2. Môi trường cần có
3. Cài dependency và build
4. Chạy mô phỏng
5. Kiểm tra topic và sensor
6. Thử cho robot chạy thẳng
7. Trạng thái sensor fusion
8. Lỗi thường gặp
9. Làm việc theo nhóm
10. Việc nên làm tiếp

## 1. Tải source

### Cách 1: dùng Git

Mở Terminal:

    cd ~
    git clone https://github.com/npgh2952005-beep/robocon2027_competition_ws_full.git
    cd ~/robocon2027_competition_ws_full

### Cách 2: tải ZIP trên GitHub

1. Mở repository trên GitHub.
2. Chọn nút **Code** rồi chọn **Download ZIP**.
3. Giải nén vào Home, ví dụ thư mục ~/robocon2027_competition_ws_full.
4. Mở Terminal và đi vào thư mục đó:

    cd ~/robocon2027_competition_ws_full

Cấu trúc chính:

    robocon2027_competition_ws_full/
    ├── README.md
    ├── docs/
    ├── src/
    │   └── robocon2027_competition_simulator/
    │       ├── config/
    │       ├── launch/
    │       ├── models/
    │       ├── urdf/
    │       └── worlds/
    └── wheel_guess_tf.py

Không chép package ROS vào build/ hoặc install/. Hai thư mục này do colcon sinh ra.

## 2. Môi trường cần có

Workspace được phát triển trên Ubuntu với ROS 2 Lyrical và Gazebo qua ros_gz. ROS 2 Lyrical có binary chính thức cho Ubuntu 26.04; cần dùng đúng cặp Ubuntu/ROS 2 và source file setup tương ứng.

Kiểm tra ROS:

    echo $ROS_DISTRO
    ros2 --help

Nếu dùng ROS 2 Lyrical:

    source /opt/ros/lyrical/setup.bash

Cài công cụ build nếu máy chưa có:

    sudo apt update
    sudo apt install -y python3-colcon-common-extensions python3-rosdep git

Khởi tạo rosdep một lần trên máy (bỏ qua lệnh init nếu máy đã khởi tạo):

    sudo rosdep init
    rosdep update

## 3. Cài dependency và build

Từ thư mục gốc workspace:

    cd ~/robocon2027_competition_ws_full
    source /opt/ros/lyrical/setup.bash
    rosdep install --from-paths src --ignore-src -r -y
    colcon build --symlink-install --packages-select robocon2027_competition_simulator
    source install/setup.bash

RTAB-Map được dùng cho lệnh LiDAR ICP bên dưới. Trên hệ thống có binary package, cài package tổng bằng:

    sudo apt install ros-$ROS_DISTRO-rtabmap-ros

Sau khi sửa bất kỳ file nào trong src/, build lại rồi source workspace:

    cd ~/robocon2027_competition_ws_full
    source /opt/ros/lyrical/setup.bash
    colcon build --symlink-install --packages-select robocon2027_competition_simulator
    source install/setup.bash

Nếu chỉ tắt/mở máy mà không sửa source, không cần build lại; mở Terminal mới và source ROS cùng install/setup.bash.

## 4. Chạy mô phỏng

Mở Terminal 1:

    source /opt/ros/lyrical/setup.bash
    cd ~/robocon2027_competition_ws_full
    source install/setup.bash
    ros2 launch robocon2027_competition_simulator competition.launch.py start_slam:=false start_navigation:=false

Launch tạo Gazebo, hai robot, controller, bridge scan/IMU/camera, EKF và các khối sân. Mặc định SLAM và Nav2 tắt. Dừng launch bằng Ctrl+C tại terminal này.

### Chạy SLAM

    ros2 launch robocon2027_competition_simulator competition.launch.py start_slam:=true start_navigation:=false

### Chạy SLAM và Nav2

    ros2 launch robocon2027_competition_simulator competition.launch.py start_slam:=true start_navigation:=true

Nav2/SLAM có thể cần cấu hình map, TF và controller khớp với robot. Nếu launch lỗi, lưu log terminal và xem mục 8.

## 5. Kiểm tra topic và sensor

Mở Terminal 2:

    source /opt/ros/lyrical/setup.bash
    cd ~/robocon2027_competition_ws_full
    source install/setup.bash
    ros2 node list

Xem topic robot1:

    ros2 topic list | grep -E 'robot1/(scan|imu|camera|odometry|diff_drive_controller)'

Kiểm tra LiDAR và dữ liệu:

    ros2 topic hz /robot1/scan
    ros2 topic echo /robot1/scan --once --field header.frame_id
    ros2 topic echo /robot1/imu --once --field header.frame_id
    ros2 topic echo /robot1/diff_drive_controller/odom --once --field pose.pose.position
    ros2 topic echo /robot1/odometry/filtered --once --field pose.pose.position

Kiểm tra đầu vào EKF:

    ros2 param get /robot1/ekf_filter_node odom0
    ros2 param get /robot1/ekf_filter_node odom1
    ros2 param get /robot1/ekf_filter_node odom2

File cấu hình là:
src/robocon2027_competition_simulator/config/ekf_robot1.yaml

Sửa file trong src/, build lại, không sửa bản được cài trong install/.

### Chạy LiDAR ICP riêng

Launch hiện tại không tự chạy ICP. Khi mô phỏng đang chạy, mở Terminal 3:

    source /opt/ros/lyrical/setup.bash
    cd ~/robocon2027_competition_ws_full
    source install/setup.bash
    ros2 run rtabmap_odom icp_odometry --ros-args \
      -r __ns:=/robot1/lidar \
      -r scan:=/robot1/scan \
      -r odom:=/robot1/odometry/lidar \
      -r /tf:=/robot1/tf \
      -r /tf_static:=/robot1/tf_static \
      -p frame_id:=robot1/base_footprint \
      -p odom_frame_id:=robot1/lidar_odom \
      -p guess_frame_id:=robot1/odom \
      -p publish_tf:=true \
      -p wait_for_transform:=0.5 \
      -p use_sim_time:=true

Kiểm tra publisher, subscriber và dữ liệu:

    ros2 topic info --verbose /robot1/odometry/lidar
    ros2 topic hz /robot1/odometry/lidar
    ros2 topic echo /robot1/odometry/lidar --once --field pose.pose.position

Chỉ chạy một tiến trình ICP cho mỗi robot/topic. Nếu Publisher count bằng 0, ICP chưa chạy, đã thoát, hoặc chưa nhận scan/TF.

## 6. Thử cho robot chạy thẳng

Ghi vị trí EKF trước khi chạy:

    ros2 topic echo /robot1/odometry/filtered --once --field pose.pose.position

Gửi lệnh tiến thẳng khoảng 3 giây:

    ros2 topic pub --rate 10 --times 30 --use-sim-time \
      /robot1/diff_drive_controller/cmd_vel \
      geometry_msgs/msg/TwistStamped \
      "{header: {stamp: now}, twist: {linear: {x: 0.1}, angular: {z: 0.0}}}"

Gửi lệnh dừng:

    ros2 topic pub --once --use-sim-time \
      /robot1/diff_drive_controller/cmd_vel \
      geometry_msgs/msg/TwistStamped \
      "{header: {stamp: now}, twist: {linear: {x: 0.0}, angular: {z: 0.0}}}"

Đọc kết quả:

    ros2 topic echo /robot1/diff_drive_controller/odom --once --field pose.pose.position
    ros2 topic echo /robot1/odometry/lidar --once --field pose.pose.position
    ros2 topic echo /robot1/odometry/filtered --once --field pose.pose.position

Một lượt chạy thẳng đã ghi nhận trên máy nhóm: LiDAR ICP x khoảng 0.365 m, EKF x khoảng 0.378 m; y của EKF gần 0. Đây là phép thử vận hành ban đầu, chưa phải chứng nhận sai số cho mọi quỹ đạo.

## 7. Trạng thái sensor fusion

| Nguồn | Topic | Cấu hình | Tình trạng trong launch hiện tại |
|---|---|---|---|
| Encoder bánh xe | /robot1/diff_drive_controller/odom | EKF odom0 | Controller và EKF được launch |
| IMU | /robot1/imu | EKF imu0 | Bridge và EKF được launch |
| LiDAR scan | /robot1/scan | Đầu vào ICP | Bridge được launch |
| RGB image + CameraInfo | /robot1/camera/image, /robot1/camera/camera_info | Dùng cho visual odometry | Bridge được launch |
| RGB-D visual odometry | /robot1/odometry/visual | EKF odom1 | Có trong cấu hình EKF; node rgbd_odometry và depth bridge chưa có trong competition.launch.py |
| LiDAR odometry | /robot1/odometry/lidar | EKF odom2 | Có trong cấu hình EKF; chạy icp_odometry riêng như mục 5 |
| EKF hợp nhất | /robot1/odometry/filtered | Output | EKF được launch |

Repository có cấu hình để EKF nhận encoder, visual odometry, LiDAR odometry và IMU. Tuy vậy, launch hiện tại chưa tự khởi động producer cho hai topic visual/LiDAR. Khi chạy sạch chỉ với lệnh launch, chưa thể khẳng định cả bốn nguồn đều đang được hợp nhất. Kiểm tra Publisher count trên từng topic trước khi kết luận.

Frame đã quan sát trong một lần chạy:

- Base: robot1/base_footprint
- Odom: robot1/odom
- LiDAR: robot1/laser_link
- Camera: robot1/camera_optical_frame
- LiDAR scan khoảng 15 Hz.

## 8. Lỗi thường gặp

### ros2 param get báo Node not found

Launch chưa chạy, EKF đã thoát, hoặc terminal chưa source ROS/workspace:

    ros2 node list | grep ekf
    ros2 topic info --verbose /robot1/odometry/filtered
    tail -n 80 ~/.ros/log/latest/launch.log

Nếu launch.log ghi process has died cho ekf_node, đọc các dòng ngay trước đó để tìm lỗi gốc.

### Lifecycle manager liên tục chờ ekf_filter_node/get_state

competition.launch.py hiện khởi chạy nav2_lifecycle_manager cho ekf_filter_node. EKF của robot_localization không cung cấp lifecycle service đó, nên manager có thể in cảnh báo chờ dù EKF đang chạy. Xác nhận node và publisher:

    ros2 node list | grep ekf
    ros2 topic info --verbose /robot1/odometry/filtered

Nếu EKF có mặt và filtered có publisher/dữ liệu thì cảnh báo manager không đồng nghĩa EKF đã chết. Đây là việc nên sửa trong launch ở nhánh tiếp theo.

### LiDAR odometry có Publisher count bằng 0

Chạy ICP ở Terminal 3 và xác nhận /robot1/scan còn dữ liệu. Nếu ICP khởi động nhưng không publish, xem log ICP và lỗi TF.

### ICP báo thiếu TF hoặc hai frame không cùng cây

    ros2 topic echo /robot1/scan --once --field header.frame_id
    ros2 run tf2_ros tf2_echo robot1/base_footprint robot1/laser_link \
      --ros-args -r /tf:=/robot1/tf -r /tf_static:=/robot1/tf_static

Frame của scan đã quan sát là robot1/laser_link. TF tĩnh base đến laser có translation z khoảng 0.33 m.

### Sửa YAML nhưng tham số chưa đổi

Build lại package và khởi động lại launch sau khi sửa file trong src/. Tham số đang chạy không tự đọc lại source.

### ros2 topic hz hiện cảnh báo context khi dùng timeout

Đây có thể là cảnh báo lúc tiến trình bị dừng bởi timeout. Có thể chạy ros2 topic hz rồi nhấn Ctrl+C sau vài giây để xem kết quả.

## 9. Làm việc theo nhóm

Mỗi người tạo branch riêng:

    cd ~/robocon2027_competition_ws_full
    git switch -c feature/ten-tinh-nang

Sau khi sửa:

    git status
    git add <file-da-sua>
    git commit -m "Mo ta thay doi"
    git push -u origin feature/ten-tinh-nang

Tạo Pull Request để nhóm review rồi mới gộp vào main. Không commit build/, install/, log/, rosbag hoặc file bí mật. Tài liệu source cũ được giữ ở docs/archive/; README tại root là hướng dẫn bàn giao hiện hành.

## 10. Việc nên làm tiếp

1. Thêm depth image bridge và launch rgbd_odometry; xác nhận /robot1/odometry/visual có đúng một publisher.
2. Đưa icp_odometry vào launch có điều kiện, hoặc ghi rõ checklist chạy riêng.
3. Bỏ lifecycle manager theo dõi ekf_filter_node; kiểm tra log không còn cảnh báo get_state lặp.
4. Ghi bag các quỹ đạo thẳng, quay tại chỗ, đường cong và đứng yên.
5. So sánh odometry với ground truth Gazebo theo toàn quỹ đạo, tính RMSE và drift.
6. Kiểm tra robot2 riêng: namespace, YAML, TF, topic, camera và EKF.
7. Sau khi ổn định, thêm RGB-D/ICP vào launch mặc định và thiết lập build/test tự động.

## Tham khảo

- [ROS 2 documentation](https://docs.ros.org/en/lyrical/)
- [ROS Index: RTAB-Map ROS](https://index.ros.org/r/rtabmap_ros/)
- [RTAB-Map ROS 2 source](https://github.com/introlab/rtabmap_ros)

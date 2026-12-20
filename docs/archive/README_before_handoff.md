# Hướng dẫn dự án ROS 2/Gazebo: hợp nhất cảm biến định vị

Tài liệu bàn giao cho nhóm tiếp tục phát triển mô phỏng robot thi đấu trong ROS 2 và Gazebo.

## 1. Mục tiêu

Hợp nhất odometry từ encoder bánh xe, visual odometry RGB-D, IMU và LiDAR bằng robot_localization EKF để xuất vị trí robot ổn định trên Gazebo.

Phạm vi đã kiểm tra trong phiên làm việc này là **robot1**. Cấu hình robot2 và kiểm thử định lượng dài hạn cần được nhóm xác nhận riêng nếu nằm trong yêu cầu đồ án.

## 2. Cấu trúc cảm biến và topic

| Nguồn | Topic | Node/nguồn | EKF |
|---|---|---|---|
| Encoder bánh xe | /robot1/diff_drive_controller/odom | diff_drive_controller | odom0 |
| RGB-D visual odometry | /robot1/odometry/visual | rgbd_odometry | odom1 |
| IMU | /robot1/imu | robot1_imu_bridge | imu0 |
| LiDAR scan | /robot1/scan | robot1_scan_bridge | Đầu vào của icp_odometry |
| LiDAR odometry | /robot1/odometry/lidar | icp_odometry trong namespace /robot1/lidar | odom2 |
| Odometry hợp nhất | /robot1/odometry/filtered | ekf_filter_node | Đầu ra EKF |

Frame quan trọng:

- Robot: robot1/base_footprint
- Odom EKF: robot1/odom
- LiDAR: robot1/laser_link
- Camera: robot1/camera_optical_frame

Trong lần kiểm tra gần nhất, scan LiDAR chạy khoảng 15 Hz. TF từ base đến LiDAR có tịnh tiến xấp xỉ (0, 0, 0.33 m). Camera có RGB, depth và CameraInfo; depth dùng encoding 32FC1.

## 3. Cài môi trường và build

Máy thử nghiệm dùng Ubuntu với ROS 2 Lyrical. Mở terminal mới sau khi khởi động máy và source môi trường:

~~~bash
source /opt/ros/lyrical/setup.bash
cd ~/robocon2027_competition_ws
colcon build --packages-select robocon2027_competition_simulator
source install/setup.bash
~~~

Chỉ cần build lại sau khi sửa file trong src/. Không cần build lại chỉ vì khởi động lại máy.

File EKF robot1 trong source:

~~~text
src/robocon2027_competition_simulator/config/ekf_robot1.yaml
~~~

EKF nhận LiDAR qua cấu hình odom2: /robot1/odometry/lidar. Hãy sửa file trong src, sau đó build để cập nhật file trong install.

## 4. Khởi động mô phỏng và ICP

### Terminal 1: chạy mô phỏng

~~~bash
source /opt/ros/lyrical/setup.bash
source ~/robocon2027_competition_ws/install/setup.bash
ros2 launch robocon2027_competition_simulator competition.launch.py start_slam:=false start_navigation:=false
~~~

### Terminal 2: chạy LiDAR ICP odometry

Trong lần chạy đã kiểm tra, launch mô phỏng chưa tự tạo publisher cho /robot1/odometry/lidar; cần chạy ICP riêng như sau:

~~~bash
source /opt/ros/lyrical/setup.bash
source ~/robocon2027_competition_ws/install/setup.bash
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
~~~

Giữ cả hai terminal chạy. Nếu launch trong tương lai được cấu hình để tự chạy ICP, kiểm tra trước bằng ros2 node list | grep icp để tránh chạy hai node ICP cùng lúc.

## 5. Kiểm tra nhanh

Chạy trong terminal thứ ba:

~~~bash
source /opt/ros/lyrical/setup.bash
source ~/robocon2027_competition_ws/install/setup.bash

ros2 param get /robot1/ekf_filter_node odom2
ros2 topic info --verbose /robot1/odometry/lidar
ros2 topic hz /robot1/odometry/lidar
~~~

Kết quả mong đợi:

- odom2 trả về /robot1/odometry/lidar.
- Topic LiDAR odometry có một publisher icp_odometry.
- Topic có một subscriber ekf_filter_node.
- Topic có dữ liệu khi ICP đang chạy và scan LiDAR đang hoạt động.

Kiểm tra đầu ra hợp nhất:

~~~bash
ros2 topic echo /robot1/odometry/filtered --once --field pose.pose.position
~~~

## 6. Bài thử chuyển động đã chạy

Robot được lệnh chạy thẳng với vận tốc x 0.1 m/s, 30 lần publish, sau đó gửi lệnh dừng. Vị trí trước khi chạy của LiDAR và EKF gần (0, 0, 0).

| Đầu ra sau khi chạy | x (m) | y (m) |
|---|---:|---:|
| LiDAR ICP | 0.36462 | -0.00686 |
| EKF hợp nhất | 0.37786 | 0.00011 |

Hai kết quả lệch nhau khoảng **1.3 cm theo x** trong lượt chạy thẳng này. Đây là kiểm tra vận hành ban đầu, chưa phải đánh giá độ chính xác tổng quát cho nhiều quỹ đạo.

Lệnh thử lại:

~~~bash
ros2 topic pub --rate 10 --times 30 --use-sim-time \
  /robot1/diff_drive_controller/cmd_vel \
  geometry_msgs/msg/TwistStamped \
  "{header: {stamp: now}, twist: {linear: {x: 0.1}, angular: {z: 0.0}}}"

ros2 topic pub --once --use-sim-time \
  /robot1/diff_drive_controller/cmd_vel \
  geometry_msgs/msg/TwistStamped \
  "{header: {stamp: now}, twist: {linear: {x: 0.0}, angular: {z: 0.0}}}"
~~~

## 7. Xử lý lỗi thường gặp

### Topic LiDAR odometry có Publisher count bằng 0

ICP chưa chạy hoặc đã thoát. Giữ mô phỏng hoạt động và chạy lệnh ở Terminal 2. Kiểm tra log ICP nếu node khởi động nhưng không publish.

### EKF báo Node not found

Launch mô phỏng chưa chạy hoặc EKF đã thoát. Source lại ROS và workspace trong terminal, khởi động launch rồi kiểm tra:

~~~bash
ros2 node list | grep ekf
~~~

### Topic có publisher và subscriber nhưng vị trí không cập nhật

Kiểm tra /robot1/scan còn publish, ICP terminal còn chạy, sau đó xem log ICP để tìm lỗi TF hoặc registration. TF sử dụng namespace /robot1/tf và /robot1/tf_static trong lệnh ICP ở trên.

## 8. Việc nhóm nên làm tiếp

1. Lặp lại bài thử với chạy thẳng, quay tại chỗ và chạy theo đường cong; lưu kết quả wheel, visual, LiDAR và EKF.
2. Ghi rosbag cho các lần thử để mọi thành viên có thể phát lại cùng dữ liệu.
3. So sánh odometry với pose ground truth từ Gazebo; tính sai số theo quỹ đạo thay vì chỉ nhìn một điểm cuối.
4. Kiểm tra độ trôi khi robot đứng yên và độ ổn định sau nhiều lần khởi động.
5. Nếu đồ án yêu cầu hai robot, kiểm tra riêng namespace, TF, YAML và topic của robot2.
6. Đưa lệnh chạy, kết quả và biểu đồ sai số vào báo cáo đồ án.

## 9. Nguyên tắc khi cập nhật

- Giữ namespace robot nhất quán, ví dụ robot1/odom và robot1/base_footprint.
- Sửa YAML trong src/, không chỉnh trực tiếp file sinh ra trong install/.
- Sau khi sửa cấu hình, build package rồi mở terminal mới và source install/setup.bash.
- Khi gửi kết quả cho nhóm, ghi rõ lệnh chạy, quỹ đạo thử, topic được ghi và thời điểm lấy dữ liệu.


import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from geometry_msgs.msg import TransformStamped
from tf2_ros import TransformBroadcaster, StaticTransformBroadcaster


class WheelGuessTF(Node):
    def __init__(self):
        super().__init__('wheel_guess_tf')

        self.wheel_tf = TransformBroadcaster(self)
        self.camera_tf = StaticTransformBroadcaster(self)

        camera = TransformStamped()
        camera.header.stamp = self.get_clock().now().to_msg()
        camera.header.frame_id = 'robot1/base_footprint'
        camera.child_frame_id = 'robot1/camera_optical_frame'
        camera.transform.translation.x = 0.2
        camera.transform.translation.y = 0.0
        camera.transform.translation.z = 0.5
        camera.transform.rotation.x = -0.5
        camera.transform.rotation.y = 0.5
        camera.transform.rotation.z = -0.5
        camera.transform.rotation.w = 0.5
        self.camera_tf.sendTransform(camera)

        self.sub = self.create_subscription(
            Odometry,
            '/robot1/diff_drive_controller/odom',
            self.odom_callback,
            10
        )

    def odom_callback(self, msg):
        tf = TransformStamped()
        tf.header.stamp = msg.header.stamp
        tf.header.frame_id = 'robot1/wheel_odom'
        tf.child_frame_id = 'robot1/base_footprint'
        tf.transform.translation.x = msg.pose.pose.position.x
        tf.transform.translation.y = msg.pose.pose.position.y
        tf.transform.translation.z = msg.pose.pose.position.z
        tf.transform.rotation = msg.pose.pose.orientation
        self.wheel_tf.sendTransform(tf)


rclpy.init()
node = WheelGuessTF()
try:
    rclpy.spin(node)
finally:
    node.destroy_node()
    rclpy.shutdown()

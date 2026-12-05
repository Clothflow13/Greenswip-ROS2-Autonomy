import rclpy
from std_msgs.msg import Bool
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult


def main():
    rclpy.init()
    nav = BasicNavigator()
    paused = False

    def pause(msg):
        nonlocal paused
        if msg.data:
            paused = True

    nav.create_subscription(Bool, '/pause_nav', pause, 10)
    try:
        goals = []
        for x, y in [(2., 0.), (4., 1.), (6., 1.)]:
            p = PoseStamped()
            p.header.frame_id = 'map'
            p.header.stamp = nav.get_clock().now().to_msg()
            p.pose.position.x, p.pose.position.y = x, y
            p.pose.orientation.w = 1.0
            goals.append(p)
        nav.followWaypoints(goals)
        if nav.goal_handle is None or not nav.goal_handle.accepted:
            nav.get_logger().error('Waypoints rejected')
            return
        sent = False
        while rclpy.ok() and not nav.isTaskComplete():
            if paused and not sent:
                nav.get_logger().warn('/pause_nav true: canceling active mission')
                sent = True
                nav.cancelTask()
        result = nav.getResult()
        nav.get_logger().info('Mission result: ' + str(result))
        if sent and result != TaskResult.CANCELED:
            nav.get_logger().error('Cancellation was not confirmed')
    finally:
        nav.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()

#! /usr/bin/env python3

import rclpy
from rclpy.node import Node
from turtlesim.msg import Pose
from geometry_msgs.msg import Twist
from turtlesim.srv import Spawn, Kill
import math

from rclpy.executors import SingleThreadedExecutor

# Spawn Positions: Ball Turtle near centre = (5.5,5.5) and some angled heading dirn(not 90/0 i mean)
# and the Player Turtle near the lect edge at like (1.0,5.5) and angled at
# 90 with x axis(up down motion)


ball_sub = '/ball_turtle/pose'
ball_pub = '/ball_turtle/cmd_vel'

player_sub = '/player_turtle/pose'
player_pub = '/player_turtle/cmd_vel'


'''Ball Logics:
->X Coordinate becomes close 11.08 means the ball has touched the right most wall
-> Y Coordinate becomes close to 11.08 means the ball has touched the topmost wall.
->Corners will take care a bit later(exact 180 degree reflection)

When Ball Touched RIght MOst Wall:
Kill the ball turtle and spawn it again instantly at the same coordinate but with heading = 180 - theta

When the ball touched the topmost and bottom wall:
Kill the ball turtle and spawn it again instantly at the same coordinate but with heading = -theta
'''


class Player(Node):
    def __init__(self):
        super().__init__('Player')
        self.sub = self.create_subscription(Pose, player_sub, self.pose_callback, 10)
        self.pub = self.create_publisher(Twist, player_pub, 10)
        self.pose = Pose()
        self.cmd_vel = Twist()

    def pose_callback(self, msg):
        self.get_logger().info(f"The turtle is at {msg.y}")


class Ball(Node):
    def __init__(self):
        super().__init__('Ball')
        self.sub = self.create_subscription(Pose, ball_sub, self.pose_callback, 10)
        self.pub = self.create_publisher(Twist, ball_pub, 10)
        self.kill_client = self.create_client(Kill, '/kill')
        self.spawn_client = self.create_client(Spawn, '/spawn')
        self.pose = Pose()
        self.cmd_vel = Twist()
        self.is_respawning = False

    def pose_callback(self, msg):
        self.pose = msg
        self.cmd_vel.linear.x = 5.0

        near_right = abs(self.pose.x - 11.08) < 0.05
        near_top_or_bottom = abs(self.pose.y - 11.08) < 0.05 or abs(self.pose.y) < 0.05

        if not near_right and not near_top_or_bottom:
            self.is_respawning = False

        if not self.is_respawning:
            if near_right:
                self.is_respawning = True
                self.respawn_ball(self.pose.x, self.pose.y, math.pi - self.pose.theta)
            elif near_top_or_bottom:
                self.is_respawning = True
                self.respawn_ball(self.pose.x, self.pose.y, -self.pose.theta)

        self.pub.publish(self.cmd_vel)

    def respawn_ball(self, x, y, theta):
        kill_future = self.kill_client.call_async(Kill.Request(name='ball_turtle'))
        kill_future.add_done_callback(
            lambda future: self.spawn_client.call_async(
                Spawn.Request(name='ball_turtle', x=float(x), y=float(y), theta=float(theta))
            )
        )


def main(args=None):
    rclpy.init(args=args)
    player = Player()
    ball = Ball()

    kill_client = player.create_client(Kill, '/kill')
    kill_client.wait_for_service()
    kill_future = kill_client.call_async(Kill.Request(name='turtle1'))
    rclpy.spin_until_future_complete(player, kill_future)

    spawn_client = player.create_client(Spawn, '/spawn')
    spawn_client.wait_for_service()

    ball_future = spawn_client.call_async(
        Spawn.Request(name='ball_turtle', x=5.5, y=5.5, theta=0.65)
    )
    rclpy.spin_until_future_complete(player, ball_future)
    player.get_logger().info(f'Spawned: {ball_future.result()}')

    player_future = spawn_client.call_async(
        Spawn.Request(name='player_turtle', x=1.0, y=5.5, theta=1.571)
    )
    rclpy.spin_until_future_complete(player, player_future)
    player.get_logger().info(f'Spawned: {player_future.result()}')

    executor = SingleThreadedExecutor()
    executor.add_node(player)
    executor.add_node(ball)

    try:
        executor.spin()
    finally:
        player.destroy_node()
        ball.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

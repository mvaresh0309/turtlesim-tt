#! /usr/bin/env python3

import rclpy
from rclpy.node import Node
from turtlesim.msg import Pose
from geometry_msgs.msg import Twist
from turtlesim.srv import Spawn, Kill, SetPen
import math

from rclpy.executors import SingleThreadedExecutor

# Spawn Positions: Ball Turtle near centre = (5.5,5.5) and some angled heading dirn(not 90/0 i mean)
# and the Player Turtle near the lect edge at like (1.0,5.5) and angled at
# 90 with x axis(up down motion)


# Btw i used AI for making the trail..that drawing shit go off ..rest all full handcoded


import random


ball_sub = '/ball_turtle/pose'
ball_pub = '/ball_turtle/cmd_vel'

player_sub = '/player_turtle/pose'
player_pub = '/player_turtle/cmd_vel'

bridge = 'ball_t_player'
flyover = 'player_t_ball'

'''Ball Logics:
->X Coordinate becomes close 11.08 means the ball has touched the right most wall
-> Y Coordinate becomes close to 11.08 means the ball has touched the topmost wall.
->Corners will take care a bit later(exact 180 degree reflection)

When Ball Touched RIght MOst Wall:
Kill the ball turtle and spawn it again instantly at the same coordinate but with heading = 180 - theta

When the ball touched the topmost and bottom wall:
Kill the ball turtle and spawn it again instantly at the same coordinate but with heading = -theta

When the ball touches the left most wall AKA, THE PLAYER!
'''

'''Player Logics:
 I should Only move the player IF AND ONLY IF the heading of the ball is in the 2nd and 3rd quadrants(that is either +(90 to 180) or -(90 to 180))
 That shud be the first big ass IF condition!
 Then with the help of the heading of ball and the current position of ball, i can predict the SUPPOSED landing position of the ball in the left wall
 with that predicted position, i could do PID(just P) and keep the speed of the player accordingly


'''


# Just to make sure in every respawn(if player misses), it follows a diff path
choices = [0.65, 0.7, 0.33, 1.0, 1.32, 0.44, 0.61, 0.67, 0.69, 0.45]


class Player(Node):
    def __init__(self):
        super().__init__('Player')
        self.sub = self.create_subscription(Pose, player_sub, self.pose_callback, 10)
        self.pub = self.create_publisher(Twist, player_pub, 10)
        self.pose = Pose()
        self.cmd_vel = Twist()

        self.kp = 1.5

        self.sub2 = self.create_subscription(Pose, bridge, self.receive_callback, 10)
        self.pub2 = self.create_publisher(Pose, flyover, 10)

    def pose_callback(self, msg):
        self.pose = msg
        self.pub2.publish(self.pose)

    def receive_callback(self, msg):
        ball_pose = msg
        if abs(ball_pose.theta) > (math.pi) / 2 and abs(ball_pose.theta) < math.pi:
            colly = ball_pose.y - (ball_pose.x - 1.0) * math.tan(ball_pose.theta)
            colly = max(0.0, min(11.08, colly))
            erry = colly - self.pose.y
            self.cmd_vel.linear.x = self.kp * erry
        else:
            self.cmd_vel.linear.x = 0.0
        self.pub.publish(self.cmd_vel)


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
        self.player_pose = Pose()

        self.pub2 = self.create_publisher(Pose, bridge, 10)
        self.sub2 = self.create_subscription(Pose, flyover, self.receive_callback, 10)

        self.pen_client = self.create_client(SetPen, '/ball_turtle/set_pen')

    def pose_callback(self, msg):
        self.pose = msg
        self.cmd_vel.linear.x = 5.0

        near_right = abs(self.pose.x - 11.08) < 0.15
        near_top_or_bottom = abs(self.pose.y - 11.08) < 0.15 or abs(self.pose.y) < 0.15

        near_player = abs(self.pose.y - self.player_pose.y) < 0.5 and abs(self.pose.x - 1.0) < 0.2

        near_left = self.pose.x < 0.15

        if not near_right and not near_top_or_bottom and not near_player and not near_left:
            self.is_respawning = False

        if not self.is_respawning:
            if near_right:
                self.is_respawning = True
                self.respawn_ball(self.pose.x, self.pose.y, math.pi - self.pose.theta)
            elif near_top_or_bottom:
                self.is_respawning = True
                self.respawn_ball(self.pose.x, self.pose.y, -self.pose.theta)
            elif near_left:
                self.is_respawning = True
                self.respawn_ball(5.5, 5.5, random.choice(choices))

        self.pub.publish(self.cmd_vel)
        self.pub2.publish(self.pose)

    def receive_callback(self, msg):
        self.player_pose = msg
        if not self.is_respawning:
            if abs(self.pose.y - self.player_pose.y) < 0.5 and abs(self.pose.x - 1.0) < 0.2:
                self.is_respawning = True
                self.respawn_ball(self.pose.x, self.pose.y, math.pi - self.pose.theta)

    def respawn_ball(self, x, y, theta):
        kill_future = self.kill_client.call_async(Kill.Request(name='ball_turtle'))
        kill_future.add_done_callback(
            lambda future: self.spawn_and_disable(x, y, theta)
        )

    def spawn_and_disable(self, x, y, theta):
        spawn_future = self.spawn_client.call_async(
            Spawn.Request(
                name='ball_turtle',
                x=float(x),
                y=float(y),
                theta=float(theta)))

        spawn_future.add_done_callback(
            lambda future: self.pen_client.call_async(
                SetPen.Request(
                    off=1)))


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
        Spawn.Request(name='ball_turtle', x=5.5, y=5.5, theta=(random.choice(choices)))
    )
    rclpy.spin_until_future_complete(player, ball_future)
    player.get_logger().info(f'Spawned: {ball_future.result()}')

    player_future = spawn_client.call_async(
        Spawn.Request(name='player_turtle', x=1.0, y=5.5, theta=1.571)
    )
    rclpy.spin_until_future_complete(player, player_future)
    player.get_logger().info(f'Spawned: {player_future.result()}')

    ball_pen_cli = player.create_client(SetPen, '/ball_turtle/set_pen')
    ball_pen_cli.wait_for_service()
    ball_pen_future = ball_pen_cli.call_async(SetPen.Request(off=1))
    rclpy.spin_until_future_complete(player, ball_pen_future)

    player_pen_cli = player.create_client(SetPen, '/player_turtle/set_pen')
    player_pen_cli.wait_for_service()
    player_pen_future = player_pen_cli.call_async(SetPen.Request(off=1))
    rclpy.spin_until_future_complete(player, player_pen_future)

    # To spin multiple nodes at the same time! Similiar to multiple core
    # processing in ESPs I GUESS????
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

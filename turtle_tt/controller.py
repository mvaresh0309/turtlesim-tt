#! /usr/bin/env python3

import rclpy
from rclpy.node import Node
from turtlesim.msg import Pose
from geometry_msgs.msg import Twist
from turtlesim.srv import Spawn, Kill

# Spawn Positions: Ball Turtle near centre = (5.5,5.5) and some angled heading dirn(not 90/0 i mean)
# and the Player Turtle near the lect edge at like (1.0,5.5) and angled at
# 90 with x axis(up down motion)


class Player(Node):
    def __init__(self):
        super().__init__('Player')


class Ball(Node):
    def __init__(self):
        super().__init__('Ball')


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
        Spawn.Request(name='ball_turtle', x=5.5, y=5.5, theta=0.785)
    )
    rclpy.spin_until_future_complete(player, ball_future)
    player.get_logger().info(f'Spawned: {ball_future.result()}')

    player_future = spawn_client.call_async(
        Spawn.Request(name='player_turtle', x=1.0, y=5.5, theta=1.571)
    )
    rclpy.spin_until_future_complete(player, player_future)
    player.get_logger().info(f'Spawned: {player_future.result()}')

    rclpy.spin(player)
    rclpy.shutdown()


if __name__ == '__main__':
    main()

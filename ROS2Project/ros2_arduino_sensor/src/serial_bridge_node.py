import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Range

import serial
import time

class SerialBridgeNode(Node):
    """
    ROS2 Node that reads data from an Arduino via serial and publishes it as ROS2 Range messages.
    """

    def __init__(self) -> None:
        super().__init__('serial_bridge_node')

        self.declare_parameter('port', '/dev/ttyACM0')
        self.declare_parameter('baudrate', 9600)
        self.declare_parameter('frame_id', 'ultrasonic_sensor_frame')
        self.declare_parameter('loop_rate_hz', 10.0)

        self.port = self.get_parameter('port').get_parameter_value().string_value
        self.baudrate = self.get_parameter('baudrate').get_parameter_value().integer_value
        self.frame_id = self.get_parameter('frame_id').get_parameter_value().string_value
        self.loop_rate_hz = self.get_parameter('loop_rate_hz').get_parameter_value().double_value

        self.publisher_ = self.create_publisher(Range, 'ultrasonic_range', 10)
        
        self.serial_conn = None
        self.connect_serial()

        self.get_logger().info(f"Initialized Serial Bridge Node. Reading {self.port} at {self.baudrate}.")
        self.timer = self.create_timer(1.0 / self.loop_rate_hz, self.timer_callback)

    def connect_serial(self) -> None:
        """Establishes connection to the serial port."""
        try:
            self.serial_conn = serial.Serial(self.port, self.baudrate, timeout=1.0)
            time.sleep(2)  # Give time for Arduino to reset
            self.get_logger().info(f"Opened serial port: {self.port}")
        except serial.SerialException as e:
            self.get_logger().error(f"Failed to open serial port {self.port}: {e}")
            self.serial_conn = None

    def timer_callback(self) -> None:
        """Reads serial data and publishes Range message."""
        if self.serial_conn is None or not self.serial_conn.is_open:
            self.connect_serial()
            if self.serial_conn is None:
                return

        try:
            if self.serial_conn.in_waiting > 0:
                line = self.serial_conn.readline().decode('utf-8').strip()
                self.process_serial_data(line)
        except serial.SerialException as e:
            self.get_logger().error(f"Error reading from serial port: {e}")
            self.serial_conn = None  # Force reconnection next iteration

    def process_serial_data(self, data: str) -> None:
        """
        Parses serial text into a Range message and publishes it.

        Assumes Arduino sends numeric distance values in meters over serial line by line.
        """
        try:
            distance = float(data)
            
            msg = Range()
            msg.header.stamp = self.get_clock().now().to_msg()
            msg.header.frame_id = self.frame_id
            msg.radiation_type = Range.ULTRASONIC
            msg.field_of_view = 0.5  # Approximate value in radians
            msg.min_range = 0.02
            msg.max_range = 4.0
            msg.range = distance
            
            self.publisher_.publish(msg)
        except ValueError:
            self.get_logger().warn(f"Received non-numeric serial data: '{data}'")

def main(args: list[str] = None) -> None:
    """Entry point for the serial_bridge_node execution."""
    rclpy.init(args=args)
    node = SerialBridgeNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Shutting down serial bridge node")
    finally:
        if node.serial_conn and node.serial_conn.is_open:
            node.serial_conn.close()
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
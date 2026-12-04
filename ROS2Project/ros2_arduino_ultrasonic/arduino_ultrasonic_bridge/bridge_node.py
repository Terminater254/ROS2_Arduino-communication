import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Range
import serial
import time

class ArduinoUltrasonicBridge(Node):
    """
    ROS2 Node that reads ultrasonic sensor data from an Arduino over serial
    and publishes it as sensor_msgs/Range topics.
    """

    def __init__(self) -> None:
        super().__init__('arduino_ultrasonic_bridge')

        self.declare_parameter('port', '/dev/ttyACM0')
        self.declare_parameter('baudrate', 9600)
        self.declare_parameter('frame_id', 'ultrasonic_link')

        port = self.get_parameter('port').get_parameter_value().string_value
        baudrate = self.get_parameter('baudrate').get_parameter_value().integer_value
        self.frame_id = self.get_parameter('frame_id').get_parameter_value().string_value

        self.publisher_ = self.create_publisher(Range, 'ultrasonic/range', 10)
        
        self.get_logger().info(f"Connecting to Arduino on {port} at {baudrate} baud...")
        
        try:
            self.serial_port = serial.Serial(port, baudrate, timeout=1.0)
            time.sleep(2) # Give Arduino time to reset
            self.get_logger().info("Serial connection established.")
        except serial.SerialException as e:
            self.get_logger().error(f"Failed to connect to serial port: {e}")
            raise e

        # Timer to read serial data periodically (e.g., 20Hz)
        self.timer = self.create_timer(0.05, self.read_serial_and_publish)

    def read_serial_and_publish(self) -> None:
        """Reads one line from serial, parses it, and publishes as Range message."""
        if not self.serial_port.is_open:
            return

        try:
            if self.serial_port.in_waiting > 0:
                line = self.serial_port.readline().decode('utf-8').strip()
                if not line:
                    return

                try:
                    # Assuming Arduino sends distance in meters as a float string
                    distance = float(line)
                    
                    header = self.get_clock().now().to_msg()
                    
                    msg = Range()
                    msg.header.stamp = header
                    msg.header.frame_id = self.frame_id
                    msg.radiation_type = Range.ULTRASONIC
                    msg.field_of_view = 0.5 # Approximately 30 degrees in radians
                    msg.min_range = 0.02 # 2 cm
                    msg.max_range = 4.0  # 4 m
                    msg.range = distance
                    
                    self.publisher_.publish(msg)
                    
                except ValueError:
                    self.get_logger().warn(f"Received malformed data: {line}")

        except serial.SerialException as e:
            self.get_logger().error(f"Error reading from serial port: {e}")
            self.serial_port.close()

def main(args: list[str] | None = None) -> None:
    """Entry point for the node."""
    rclpy.init(args=args)
    try:
        node = ArduinoUltrasonicBridge()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    except serial.SerialException:
        pass
    finally:
        rclpy.shutdown()

if __name__ == '__main__':
    main()
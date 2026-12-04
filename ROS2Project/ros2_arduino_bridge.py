import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32
import serial
import struct

class UltrasonicToSerialNode(Node):
    def __init__(self):
        super().__init__('ultrasonic_to_serial')

        # Declare parameters for serial port settings
        self.declare_parameter('port', '/dev/ttyACM0')
        self.declare_parameter('baudrate', 9600)

        port = self.get_parameter('port').get_value()
        baudrate = self.get_parameter('baudrate').get_value()

        # Initialize serial connection
        try:
            self.get_logger().info(f"Opening serial port: {port} at {baudrate} baud")
            self.serial_port = serial.Serial(port, baudrate, timeout=1.0)
            # Short delay to allow Arduino to reset after serial connection
            import time
            time.sleep(2) 
        except serial.SerialException as e:
            self.get_logger().error(f"Failed to open serial port {port}: {e}")
            # Raise exception to stop the node initialization
            raise

        # Create subscription to 'ultrasonic_distance' topic
        self.subscription = self.create_subscription(
            Float32,
            'ultrasonic_distance',
            self.distance_callback,
            10) # QoS profile depth
        
        self.get_logger().info("ROS2 to Serial Bridge Node initialized.")

    def distance_callback(self, msg: Float32):
        """Callback function triggered when new data is received from ROS."""
        distance = msg.data
        
        try:
            # Prepare data to send. Here, sending as binary for efficiency.
            # 'f' means float (4 bytes) in little-endian format.
            payload = struct.pack('<f', distance)
            
            # Send data over serial
            bytes_written = self.serial_port.write(payload)
            
            # Optional: ensure data is flushed out
            self.serial_port.flush()

            # Logging for debugging
            # self.get_logger().debug(f"Received: {distance}, Sent {bytes_written} bytes.")
            
        except serial.SerialTimeoutException:
            self.get_logger().warn("Serial write timed out.")
        except serial.SerialException as e:
            self.get_logger().error(f"Error writing to serial: {e}")

    def destroy_node(self):
        """Clean up resources before shutting down."""
        if hasattr(self, 'serial_port') and self.serial_port.is_open:
            self.serial_port.close()
            self.get_logger().info("Closed serial port.")
        super().destroy_node()

def main(args=None):
    rclpy.init(args=args)
    
    node = None
    try:
        node = UltrasonicToSerialNode()
        # Spin the node to process incoming messages
        rclpy.spin(node)
    except Exception as e:
        # Catch errors during initialization
        pass
    finally:
        # Shutdown ROS2 context and destroy node cleanly
        if node:
            node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
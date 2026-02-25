"""
E-ink display driver wrapper for Magic Mirror.
Handles communication with the Waveshare e-Paper display.
"""

from typing import Optional
from PIL import Image

from .logging import get_logger


class DisplayDriver:
    """Wrapper for Waveshare e-Paper display."""

    def __init__(self, rotate: int = 0, simulate: bool = False):
        """
        Initialize display driver.

        Args:
            rotate: Display rotation in degrees (0, 90, 180, 270)
            simulate: If True, simulate display without hardware
        """
        self.rotate = rotate
        self.simulate = simulate
        self.logger = get_logger()
        self.epd = None

        if not simulate:
            try:
                # Import Waveshare library
                from waveshare_epd import epd7in5b_V2
                self.epd = epd7in5b_V2.EPD()
                self.logger.info("Waveshare e-Paper driver loaded")
            except ImportError as e:
                self.logger.warning(
                    f"Could not import Waveshare driver: {e}. "
                    f"Running in simulation mode."
                )
                self.simulate = True
            except Exception as e:
                self.logger.error(f"Failed to initialize display: {e}")
                self.simulate = True

    def init(self) -> None:
        """Initialize the display hardware."""
        if self.simulate:
            self.logger.info("Display: simulation mode (no hardware)")
            return

        try:
            self.logger.info("Initializing e-Paper display...")
            self.epd.init()
            self.logger.info("Display initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize display: {e}")
            self.simulate = True

    def clear(self) -> None:
        """Clear the display to white."""
        if self.simulate:
            self.logger.info("Display: would clear screen")
            return

        try:
            self.logger.info("Clearing display...")
            self.epd.Clear()
            self.logger.info("Display cleared")
        except Exception as e:
            self.logger.error(f"Failed to clear display: {e}")

    def display(self, black_image: Image.Image, red_image: Image.Image) -> None:
        """
        Display images on the e-Paper screen.

        Args:
            black_image: Image for black layer
            red_image: Image for red layer
        """
        if self.simulate:
            self.logger.info("Display: would update screen (simulation mode)")
            return

        try:
            # Rotate images if needed
            if self.rotate != 0:
                black_image = black_image.rotate(self.rotate, expand=True)
                red_image = red_image.rotate(self.rotate, expand=True)

            self.logger.info("Updating display...")

            # Convert images to format expected by driver
            black_buffer = self.epd.getbuffer(black_image)
            red_buffer = self.epd.getbuffer(red_image)

            # Update display
            self.epd.display(black_buffer, red_buffer)

            self.logger.info("Display updated successfully")

        except Exception as e:
            self.logger.error(f"Failed to update display: {e}")

    def sleep(self) -> None:
        """Put the display into sleep mode to save power."""
        if self.simulate:
            self.logger.info("Display: would enter sleep mode")
            return

        try:
            self.logger.info("Putting display to sleep...")
            self.epd.sleep()
            self.logger.info("Display sleeping")
        except Exception as e:
            self.logger.error(f"Failed to put display to sleep: {e}")

    def get_dimensions(self) -> tuple[int, int]:
        """
        Get display dimensions.

        Returns:
            Tuple of (width, height) in pixels
        """
        if self.epd:
            return (self.epd.width, self.epd.height)
        else:
            # Default for Waveshare 7.5" V2
            return (800, 480)

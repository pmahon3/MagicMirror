"""
Display rendering for Magic Mirror.
Creates the image to be displayed on the e-ink screen.
"""

from datetime import datetime
from io import BytesIO
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

import qrcode
from PIL import Image, ImageDraw, ImageFont

from .calendar import parse_event_time
from .logging import get_logger

# Color constants for the red/black e-ink display
BLACK = 0
WHITE = 255
RED = 128  # Red color for highlights


class DisplayRenderer:
    """Renders display content for e-ink screen."""

    def __init__(
        self,
        width: int = 800,
        height: int = 480,
        timezone: str = "UTC"
    ):
        """
        Initialize renderer.

        Args:
            width: Display width in pixels
            height: Display height in pixels
            timezone: Timezone string
        """
        self.width = width
        self.height = height
        self.timezone = ZoneInfo(timezone)
        self.logger = get_logger()

        # Load fonts (with fallbacks)
        self.font_large = self._load_font(32)
        self.font_medium = self._load_font(24)
        self.font_normal = self._load_font(18)
        self.font_small = self._load_font(14)

    def _load_font(self, size: int) -> ImageFont.FreeTypeFont:
        """
        Load a font with fallback to default.

        Args:
            size: Font size

        Returns:
            Font object
        """
        try:
            # Try to load a common system font
            return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
        except Exception:
            try:
                return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size)
            except Exception:
                self.logger.warning(f"Could not load TrueType font, using default")
                return ImageFont.load_default()

    def render_dashboard(
        self,
        events: List[Dict[str, Any]],
        chores: List[Dict[str, Any]],
        webapp_url: str,
        offline_mode: bool = False
    ) -> tuple[Image.Image, Image.Image]:
        """
        Render the complete dashboard.

        Args:
            events: List of calendar events
            chores: List of today's chores
            webapp_url: URL for the web app QR code
            offline_mode: Whether running in offline mode

        Returns:
            Tuple of (black_image, red_image) for the two-color display
        """
        # Create images for black and red layers
        black_img = Image.new('L', (self.width, self.height), WHITE)
        red_img = Image.new('L', (self.width, self.height), WHITE)

        black_draw = ImageDraw.Draw(black_img)
        red_draw = ImageDraw.Draw(red_img)

        y_offset = 20

        # Header with date and time
        y_offset = self._draw_header(red_draw, y_offset, offline_mode)

        # Calendar events section
        y_offset = self._draw_calendar_section(black_draw, y_offset, events)

        # Chores section (in red for emphasis)
        y_offset = self._draw_chores_section(red_draw, black_draw, y_offset, chores)

        # QR code for web app
        self._draw_qr_code(black_img, webapp_url)

        return black_img, red_img

    def _draw_header(
        self,
        draw: ImageDraw.ImageDraw,
        y: int,
        offline_mode: bool
    ) -> int:
        """
        Draw the header with date and time.

        Args:
            draw: ImageDraw object (red layer)
            y: Current y position
            offline_mode: Whether in offline mode

        Returns:
            New y position
        """
        now = datetime.now(self.timezone)
        date_str = now.strftime("%A, %B %d")
        time_str = now.strftime("%I:%M %p").lstrip('0')

        # Draw date
        draw.text((20, y), date_str, fill=BLACK, font=self.font_large)
        y += 40

        # Draw time
        draw.text((20, y), time_str, fill=BLACK, font=self.font_medium)
        y += 35

        # Offline indicator if applicable
        if offline_mode:
            draw.text((20, y), "[OFFLINE MODE]", fill=BLACK, font=self.font_small)
            y += 25

        # Separator line
        draw.line([(20, y), (self.width - 20, y)], fill=BLACK, width=2)
        y += 15

        return y

    def _draw_calendar_section(
        self,
        draw: ImageDraw.ImageDraw,
        y: int,
        events: List[Dict[str, Any]]
    ) -> int:
        """
        Draw calendar events section.

        Args:
            draw: ImageDraw object (black layer)
            y: Current y position
            events: List of calendar events

        Returns:
            New y position
        """
        # Section title
        draw.text((20, y), "UPCOMING", fill=BLACK, font=self.font_medium)
        y += 35

        if not events:
            draw.text((40, y), "No upcoming events", fill=BLACK, font=self.font_normal)
            y += 30
        else:
            # Draw up to 5 events
            for event in events[:5]:
                y = self._draw_event(draw, y, event)

        y += 15
        return y

    def _draw_event(
        self,
        draw: ImageDraw.ImageDraw,
        y: int,
        event: Dict[str, Any]
    ) -> int:
        """
        Draw a single calendar event.

        Args:
            draw: ImageDraw object
            y: Current y position
            event: Event dictionary

        Returns:
            New y position
        """
        # Parse event time
        start_time = parse_event_time(event['start'], self.timezone)
        all_day = event.get('all_day', False)

        # Format time
        if all_day:
            time_str = "All Day"
        else:
            time_str = start_time.strftime("%I:%M %p").lstrip('0')

        # Draw time
        draw.text((40, y), time_str, fill=BLACK, font=self.font_small)

        # Draw summary
        summary = event.get('summary', 'No Title')
        # Truncate if too long
        if len(summary) > 40:
            summary = summary[:37] + "..."

        draw.text((140, y), summary, fill=BLACK, font=self.font_normal)
        y += 28

        return y

    def _draw_chores_section(
        self,
        red_draw: ImageDraw.ImageDraw,
        black_draw: ImageDraw.ImageDraw,
        y: int,
        chores: List[Dict[str, Any]]
    ) -> int:
        """
        Draw chores section.

        Args:
            red_draw: ImageDraw object for red layer
            black_draw: ImageDraw object for black layer
            y: Current y position
            chores: List of today's chores

        Returns:
            New y position
        """
        # Section title in red
        red_draw.text((20, y), "TODAY'S CHORES", fill=BLACK, font=self.font_medium)
        y += 40

        if not chores:
            red_draw.text((40, y), "All done for today!", fill=BLACK, font=self.font_normal)
            y += 30
        else:
            for chore in chores:
                y = self._draw_chore(red_draw, black_draw, y, chore)

        return y

    def _draw_chore(
        self,
        red_draw: ImageDraw.ImageDraw,
        black_draw: ImageDraw.ImageDraw,
        y: int,
        chore: Dict[str, Any]
    ) -> int:
        """
        Draw a single chore.

        Args:
            red_draw: ImageDraw object for red layer
            black_draw: ImageDraw object for black layer
            y: Current y position
            chore: Chore dictionary

        Returns:
            New y position
        """
        name = chore.get('name', 'Unknown')
        status = chore.get('status', 'active')
        days_overdue = chore.get('days_overdue', 0)

        # Draw checkbox
        checkbox_x = 40
        checkbox_y = y + 2
        checkbox_size = 20

        # Draw checkbox border in black
        black_draw.rectangle(
            [(checkbox_x, checkbox_y), (checkbox_x + checkbox_size, checkbox_y + checkbox_size)],
            outline=BLACK,
            width=2
        )

        # Fill checkbox if done
        if status == 'done':
            black_draw.line(
                [(checkbox_x + 4, checkbox_y + 10), (checkbox_x + 8, checkbox_y + 16)],
                fill=BLACK,
                width=3
            )
            black_draw.line(
                [(checkbox_x + 8, checkbox_y + 16), (checkbox_x + 16, checkbox_y + 4)],
                fill=BLACK,
                width=3
            )

        # Draw chore name in red
        chore_text = name
        if len(chore_text) > 35:
            chore_text = chore_text[:32] + "..."

        red_draw.text((checkbox_x + 30, y), chore_text, fill=BLACK, font=self.font_normal)

        # Draw overdue indicator if applicable
        if days_overdue > 0 and status == 'active':
            overdue_text = f"({days_overdue}d overdue)"
            red_draw.text((checkbox_x + 30, y + 22), overdue_text, fill=BLACK, font=self.font_small)
            y += 50
        else:
            y += 32

        return y

    def _draw_qr_code(
        self,
        black_img: Image.Image,
        url: str
    ) -> None:
        """
        Draw QR code in bottom right corner.

        Args:
            black_img: Image object to draw on
            url: URL to encode in QR code
        """
        try:
            # Generate QR code
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=3,
                border=2
            )
            qr.add_data(url)
            qr.make(fit=True)

            qr_img = qr.make_image(fill_color="black", back_color="white")

            # Calculate position (bottom right)
            qr_width, qr_height = qr_img.size
            x = self.width - qr_width - 20
            y = self.height - qr_height - 20

            # Paste QR code onto black image
            black_img.paste(qr_img, (x, y))

            # Add label
            draw = ImageDraw.Draw(black_img)
            label_y = y - 20
            draw.text((x, label_y), "Scan to manage", fill=BLACK, font=self.font_small)

        except Exception as e:
            self.logger.error(f"Failed to generate QR code: {e}")

    def save_preview(
        self,
        black_img: Image.Image,
        red_img: Image.Image,
        filename: str
    ) -> None:
        """
        Save a preview image combining both layers.

        Args:
            black_img: Black layer image
            red_img: Red layer image
            filename: Output filename
        """
        try:
            # Create RGB image
            preview = Image.new('RGB', (self.width, self.height), (255, 255, 255))
            pixels = preview.load()

            black_pixels = black_img.load()
            red_pixels = red_img.load()

            for y in range(self.height):
                for x in range(self.width):
                    black_val = black_pixels[x, y]
                    red_val = red_pixels[x, y]

                    if red_val < 200:
                        # Red pixel
                        pixels[x, y] = (255, 0, 0)
                    elif black_val < 200:
                        # Black pixel
                        pixels[x, y] = (0, 0, 0)
                    else:
                        # White pixel
                        pixels[x, y] = (255, 255, 255)

            preview.save(filename)
            self.logger.info(f"Saved preview to {filename}")

        except Exception as e:
            self.logger.error(f"Failed to save preview: {e}")

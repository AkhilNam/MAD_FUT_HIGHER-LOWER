import cv2
import numpy as np
import sys
import os

def find_coordinates(image_path):
    if not os.path.exists(image_path):
        print(f"Error: File not found at {image_path}")
        return

    img = cv2.imread(image_path)
    if img is None:
        print("Error: Failed to load image.")
        return

    print(f"Image Shape: {img.shape}")
    
    # Analyze central area for the orange box
    # The orange box seems to be around the left-center-ish (Top Left of the card)
    # RATING color is roughly: Orange/Yellow.
    # Let's define a range for that orange color.
    # In BGR, orange is approx (0-100, 100-200, 200-255)
    
    lower_orange = np.array([0, 100, 200])
    upper_orange = np.array([80, 200, 255])
    
    # Or convert to HSV
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    # Orange is roughly Hue 10-25
    lower_hsv = np.array([5, 150, 150])
    upper_hsv = np.array([25, 255, 255])
    
    mask = cv2.inRange(hsv, lower_hsv, upper_hsv)
    
    # Find contours
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    print("\nPotential Orange Areas (Stat Box):")
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        if w > 20 and h > 20: # Filter small noise
            print(f"Rect: x={x}, y={y}, w={w}, h={h}")
            center_x = x + w//2
            center_y = y + h//2
            print(f"  Center: ({center_x}, {center_y})")

    # The Stat TYPE (e.g. "RATING") is yellow text.
    # The NEXT POSITION (e.g. "CM") is in a purple/black circle on the right.
    # The "HIGHER" button is also orange.
    
    # Let's manually inspect some regions if providing coordinates is hard.
    # I'll just output the likely regions for now.
    
    # Save the mask for debugging
    cv2.imwrite("debug_mask.jpg", mask)
    print("\nSaved debug_mask.jpg. Please check if the stat box is highlighted.")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python find_bounds.py <image_path>")
    else:
        find_coordinates(sys.argv[1])

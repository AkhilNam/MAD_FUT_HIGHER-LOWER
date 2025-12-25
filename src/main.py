import argparse
import os
import sys

# Ensure src is in path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from vision import VisionSystem
from model import StatModel

def main():
    parser = argparse.ArgumentParser(description="Madfut Higher/Lower Solver")
    parser.add_argument("image_path", help="Path to the screenshot")
    parser.add_argument("--data", default="data/stats.csv", help="Path to stats database")
    parser.add_argument("--debug", action="store_true", help="Enable debug crops")
    args = parser.parse_args()

    # validate paths
    if not os.path.exists(args.image_path):
        print(f"Error: Image not found at {args.image_path}")
        return

    data_path = args.data
    # If standard path not found, try relative to script
    if not os.path.exists(data_path):
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        data_path = os.path.join(base, "data", "stats.csv")
    
    if not os.path.exists(data_path):
        print(f"Error: Stats data not found at {data_path}")
        return

    print("=== Madfut Higher/Lower Solver ===")
    
    # 1. Vision
    print("Processing image...")
    vision = VisionSystem(debug=args.debug)
    try:
        img = vision.load_image(args.image_path)
        features = vision.extract_features(img)
    except Exception as e:
        print(f"Vision Error: {e}")
        return

    print(f"Detected:")
    print(f"  Current Value: {features['current_value']}")
    print(f"  Stat Type:     {features['stat_type']}")
    print(f"  Next Position: {features['next_position']}")
    # print(f"  (Debug Text):  {features['debug_text']}")

    if features['current_value'] is None:
        print("Error: Could not read Current Value.")
        return
    if features['stat_type'] is None:
        print("Warning: Could not read Stat Type. Defaulting to 'RATING' or UNSURE.")
        # Proceed if we can?
    
    # 2. Model
    print("Calculating probabilities...")
    model = StatModel(data_path)
    p_high, p_low, advice = model.get_probability(
        features['current_value'],
        features['stat_type'],
        features['next_position']
    )

    print("\nAnalysis:")
    print(f"  Chance NEXT card is HIGHER: {p_high:.2%}")
    print(f"  Chance NEXT card is LOWER:  {p_low:.2%}")
    print(f"  Recommendation:             {advice}")

if __name__ == "__main__":
    main()

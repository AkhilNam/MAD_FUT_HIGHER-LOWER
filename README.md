# Madfut Higher/Lower Solver

A Python tool to analyze Madfut "Higher or Lower" screenshots and predict the probability of the next stat.

## Quick Start

**Interactive Mode**:
Double-click `solver.bat`. It will ask you to enter or paste the path to your screenshot.

**Drag and Drop**:
Drag your screenshot file from **File Explorer** (not VS Code) onto the `solver.bat` file.

**Command Line**:
```powershell
python src/main.py path/to/screenshot.png --data data/stats.csv
```

## Requirements

*   Python 3.8+
*   Dependencies:
    ```bash
    pip install opencv-python pandas easyocr torch
    ```

## How It Works

1.  **Vision**: Extracts the Current Stat (e.g., "86"), Stat Type (e.g., "RATING"), and Next Position Hint (e.g., "CM") from the image.
2.  **Probability**: Looks up player data in `data/stats.csv` for the given position.
3.  **Prediction**: Calculates the % chance of the next card being Higher or Lower.

## Structure

*   `src/`: Source code (`main.py`, `vision.py`, `model.py`).
*   `data/`: Data storage (`stats.csv`).
*   `tools/`: Helper utilities.
*   `solver.bat`: Windows convenience script.

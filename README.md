# Modern Puzzle Game

A polished desktop sliding puzzle game built with Python and Tkinter.

## Features

- Modern centered desktop UI
- Easy, Medium, and Hard difficulty levels
- Move counter and live timer
- Solvable shuffle logic
- Win detection with result popup
- Light and dark theme toggle
- Best score saving by difficulty

## Game Rules

- Arrange the numbered tiles in ascending order.
- The empty space stays in the bottom-right corner when solved.
- You can only move tiles that are directly next to the empty space.
- Finish in fewer moves and less time to improve your best score.

## Difficulty Levels

- Easy: 3x3 grid
- Medium: 4x4 grid
- Hard: 5x5 grid

## Requirements

- Python 3
- Tkinter

Tkinter is included with most standard Python installations.

## How to Run

From the project folder, run:

```bash
python3 PuzzleGame.py
```

## Project File

- `PuzzleGame.py`: main application, puzzle logic, UI, timer, score saving, and event handling

## Saved Data

The game stores best scores in:

- `puzzle_best_scores.json`

This file is created automatically after completing a puzzle with a score.

## Gameplay Flow

1. Launch the game.
2. Choose a difficulty level.
3. Start moving tiles after the board is shuffled.
4. Track your time and move count.
5. Solve the board to see your result.
6. Restart or switch difficulty to play again.

## Notes

- Only valid tile moves are allowed.
- Each new game starts with a shuffled, playable board.
- The timer starts on your first move.

# Fish!

A strategic hexagonal board game built with Python and the Arcade library. Compute your moves, outsmart your opponents, and collect the most fish before the ice melts!



## Game Overview

Fish! is a strategy game for 2-4 players (human or AI). The game takes place on a hexagonal grid of ice floes, each containing 1, 2, or 3 fish.
*   Goal: Collect the most fish by moving your penguins across the board.
*   Twist: When a penguin moves from a tile, that tile (ice floe) melts and disappears! This disconnects the board, trapping penguins and limiting movement.

## Features

*   2-4 Players: Support for any combination of Human vs. AI players.
*   Smart AI:
    *   Easy Mode: A greedy AI that always takes the best immediate move.
    *   Hard Mode: A "Max-n" algorithm lookahead AI that plans several moves ahead.
*   Dynamic Visuals:
    *   Animated snow particle system.
    *   Pulse effects and UI animations.
    *   Hexagonal grid with custom fish sprites.
*   Sound & Music: Background ambiance and sound effects for gameplay actions.

## Installation & Requirements

1.  Python 3.7+ is required.
2.  Install the Arcade library:

```bash
pip install arcade
```
(No other external dependencies required)

## How to Run

Navigate to the project directory and run:

```bash
python main.py
```

## Controls

### Menu Screen
*   Arrow Keys (Left / Right): Change number of Players (2–4).
*   A / D: Change number of Human players.
*   W / S: Toggle AI Difficulty (Easy/Hard).
*   ENTER: Start the game.

### Gameplay
*   Mouse:
    *   Placement Phase: Click on any tile with 1 fish to place your penguin.
    *   Movement Phase: Click your penguin to select it, then click a valid adjacent tile to move.
*   ESC: Deselect current penguin.

## Strategy Tips
*   Don't just be greedy: Sometimes a 1-fish tile is better if it blocks an opponent's path to a goldmine.
*   Cut off board sections: Try to isolate yourself in a region full of fish where opponents can't reach you.
*   Hard AI is ruthless: It uses the Max-n algorithm to search deeply for the optimal move.

## Project Structure
*   main.py - The core game logic, rendering, and AI.
*   pictures/ - Assets for penguins and fish.
*   sounds/ - Audio files.

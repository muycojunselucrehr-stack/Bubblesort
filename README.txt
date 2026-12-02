BUBBLE SORT ALGORITHM VISUALIZER
================================

Files
-----
- bubble_sort_visualizer.py : Complete Tkinter application
- best_case.csv             : Already-sorted data (optimized best case)
- average_case.csv          : Mixed data
- worst_case.csv            : Reverse-sorted data

How to run
----------
1. Install Python 3.10 or later if needed.
2. Extract all files into one folder.
3. Open a terminal or command prompt in that folder.
4. Run: python bubble_sort_visualizer.py

Tkinter is included with most standard Python installations. On some Linux systems,
install the OS package python3-tk if Tkinter is missing.

Features
--------
- Vertical bar visualization with value labels and indexes
- Synchronized source-code highlighting and step explanations
- Compare and swap highlighting
- Start, Pause, Resume, Reset, and Next Step controls
- Adjustable animation speed
- Manual comma-separated input and CSV import
- Comparison and swap counters
- Best/average/worst sample datasets

Algorithm notes
---------------
This app uses optimized Bubble Sort with an early-stop check:
- Best case: O(n), when the list is already sorted
- Average case: O(n^2)
- Worst case: O(n^2), for reverse-sorted input
- Auxiliary space: O(1), excluding the visualization trace stored by the app

The visualizer stores an execution trace to support reliable stepping and source
highlighting. That trace uses extra memory for teaching purposes; the sorting
algorithm itself uses constant auxiliary space.

CSV format
----------
One integer per row is accepted. A single header such as "number" is also accepted.
You can also load a row containing comma-separated integers.

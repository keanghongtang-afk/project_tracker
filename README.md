# Tracker

## Overview

**Tracker** is a simple project progress tracker designed to help developers and workers see how much progress they have made on their projects.

When working on a project for a long time, it can sometimes feel like you're not making any progress, even when you've actually accomplished a lot. Tracker helps visualize your progress and gives you a clearer idea of what has been completed and what still needs to be done.

The goal is to provide a simple way to:

* Track the completion rate of your projects
* See how much progress you've made
* Identify what is still missing
* Stay motivated when you're feeling stuck or unproductive

## Technologies

* **Language:** Python
* **Package Manager:** uv
* **GUI:** Tkinter

## Installation

Clone the repository:

```bash
git clone https://github.com/keanghongtang-afk/project_tracker.git
cd project_tracker
```

Install the dependencies:

```bash
uv pip install
```

Before running the application, create a `.env` file in the project directory and set the `ROOT` variable to the folder containing the projects you want to track.

Example:

```env
ROOT=/path/to/your/projects
```

Then start the application:

```bash
uv run ./main.py
```

## Usage

Tracker automatically detects the completion rate of each project based on the files and folders in your configured project directory.

You can also manually adjust the completion rate if you believe the automatically calculated value is inaccurate.

The program will detect your .md files as most developer use it as their plan, so by detecting it, it will get good accuracy on the completion rate.

> **Note:** The project is still under development, so the completion rate detection may not always be accurate. Feedback and improvements are welcome.

#!/usr/bin/env python3
"""
State Management Tool for Stateful Agent
Provides utilities for managing agent state across sessions.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional


class StateManager:
    """Manages persistent state for the stateful agent."""
    
    def __init__(self, state_dir: str = "state"):
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        
    def _load_json(self, filename: str) -> Dict[str, Any]:
        """Load JSON state file."""
        filepath = self.state_dir / filename
        if filepath.exists():
            with open(filepath, 'r') as f:
                return json.load(f)
        return {}
    
    def _save_json(self, filename: str, data: Dict[str, Any]) -> None:
        """Save JSON state file."""
        filepath = self.state_dir / filename
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2, default=str)
    
    def get_current_state(self) -> Dict[str, Any]:
        """Get the current agent state."""
        return self._load_json("current_state.json")
    
    def update_state(self, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update the current state with new values."""
        state = self.get_current_state()
        state.update(updates)
        state["lastUpdated"] = datetime.utcnow().isoformat() + "Z"
        self._save_json("current_state.json", state)
        return state
    
    def get_agent_config(self) -> Dict[str, Any]:
        """Get agent configuration."""
        return self._load_json("agent_state.json")
    
    def get_tasks(self) -> Dict[str, Any]:
        """Get all tasks."""
        return self._load_json("tasks.json")
    
    def add_task(self, task: Dict[str, Any]) -> None:
        """Add a new task."""
        tasks = self.get_tasks()
        task["id"] = f"task-{len(tasks.get('activeTasks', [])) + 1:03d}"
        tasks.setdefault("activeTasks", []).append(task)
        tasks["lastTaskUpdate"] = datetime.utcnow().isoformat() + "Z"
        self._save_json("tasks.json", tasks)
    
    def complete_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Mark a task as completed."""
        tasks = self.get_tasks()
        for i, task in enumerate(tasks.get("activeTasks", [])):
            if task.get("id") == task_id:
                task["status"] = "completed"
                tasks.setdefault("completedTasks", []).append(task)
                tasks["activeTasks"].pop(i)
                tasks["lastTaskUpdate"] = datetime.utcnow().isoformat() + "Z"
                self._save_json("tasks.json", tasks)
                return task
        return None
    
    def set_context(self, key: str, value: Any) -> None:
        """Set a context value."""
        state = self.get_current_state()
        state.setdefault("context", {})[key] = value
        state["lastUpdated"] = datetime.utcnow().isoformat() + "Z"
        self._save_json("current_state.json", state)
    
    def get_context(self, key: str) -> Optional[Any]:
        """Get a context value."""
        state = self.get_current_state()
        return state.get("context", {}).get(key)


# CLI Interface
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="State Manager CLI")
    subparsers = parser.add_subparsers(dest="command")
    
    # State commands
    state_parser = subparsers.add_parser("state", help="Manage state")
    state_parser.add_argument("--get", action="store_true", help="Get current state")
    state_parser.add_argument("--set", nargs=2, metavar=("KEY", "VALUE"), help="Set state value")
    
    # Task commands
    task_parser = subparsers.add_parser("task", help="Manage tasks")
    task_parser.add_argument("--list", action="store_true", help="List all tasks")
    task_parser.add_argument("--add", nargs=1, metavar="DESC", help="Add a task")
    task_parser.add_argument("--complete", nargs=1, metavar="ID", help="Complete a task")
    
    # Context commands
    context_parser = subparsers.add_parser("context", help="Manage context")
    context_parser.add_argument("--get", nargs=1, metavar="KEY", help="Get context value")
    context_parser.add_argument("--set", nargs=2, metavar=("KEY", "VALUE"), help="Set context value")
    
    args = parser.parse_args()
    sm = StateManager()
    
    if args.command == "state":
        if args.get:
            print(json.dumps(sm.get_current_state(), indent=2))
        elif args.set:
            key, value = args.set
            sm.set_context(key, value)
            print(f"Set {key} = {value}")
    
    elif args.command == "task":
        if args.list:
            print(json.dumps(sm.get_tasks(), indent=2))
        elif args.add:
            sm.add_task({"description": args.add[0], "status": "pending", "priority": "medium"})
            print(f"Added task: {args.add[0]}")
        elif args.complete:
            task = sm.complete_task(args.complete[0])
            if task:
                print(f"Completed task: {task['description']}")
            else:
                print("Task not found")
    
    elif args.command == "context":
        if args.get:
            print(sm.get_context(args.get[0]))
        elif args.set:
            key, value = args.set
            sm.set_context(key, value)
            print(f"Set context {key} = {value}")
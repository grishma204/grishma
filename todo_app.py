from __future__ import annotations

# Safe import of tkinter for headless/missing-Tk environments
try:
    import tkinter as tk
    from tkinter import messagebox, simpledialog, filedialog
    TK_IMPORT_ERROR = None
except Exception as _e:  # pragma: no cover
    tk = None  # type: ignore[assignment]
    messagebox = simpledialog = filedialog = None  # type: ignore[assignment]
    TK_IMPORT_ERROR = _e
import time
import threading
import json
from PIL import Image
import os


class ToDoApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("All-in-One To-Do List App")

        self.tasks = []
        self.task_reminders = {}

        # Background Image container
        self.background_label = tk.Label(root)
        self.background_label.place(relwidth=1, relheight=1)

        # Task Entry
        self.task_entry = tk.Entry(root, width=40)
        self.task_entry.pack(pady=10)

        self.add_button = tk.Button(root, text="Add Task", command=self.add_task)
        self.add_button.pack()

        self.listbox = tk.Listbox(root, width=50, height=10)
        self.listbox.pack(pady=10)

        self.delete_button = tk.Button(root, text="Delete Selected Task", command=self.delete_task)
        self.delete_button.pack(pady=5)

        # Timer
        self.timer_label = tk.Label(root, text="Timer: 00:00", font=("Helvetica", 14))
        self.timer_label.pack(pady=10)

        self.timer_button = tk.Button(root, text="Set Timer (mins)", command=self.set_timer)
        self.timer_button.pack()

        self.remaining_time = 0
        self.timer_running = False

        # Wallpaper
        self.wallpaper_button = tk.Button(root, text="Change Wallpaper", command=self.change_wallpaper)
        self.wallpaper_button.pack(pady=10)

        # Subtasks
        self.subtask_button = tk.Button(root, text="Add Subtasks to Selected", command=self.add_subtasks)
        self.subtask_button.pack()

        # Reminder
        self.reminder_button = tk.Button(root, text="Set Reminder", command=self.set_reminder)
        self.reminder_button.pack(pady=10)

        # Save/Load buttons row
        self.bottom_frame = tk.Frame(root)
        self.bottom_frame.pack(pady=5)

        self.save_button = tk.Button(self.bottom_frame, text="Save Tasks", command=self.save_tasks)
        self.save_button.pack(side="left", padx=10)

        self.load_button = tk.Button(self.bottom_frame, text="Load Tasks", command=self.load_tasks)
        self.load_button.pack(side="left", padx=10)

        # Keep a reference for the current wallpaper image to prevent GC
        self.wallpaper_img = None

    def add_task(self) -> None:
        task = self.task_entry.get()
        if task:
            self.tasks.append({"task": task, "subtasks": []})
            self.update_listbox()
            self.task_entry.delete(0, tk.END)
        else:
            messagebox.showwarning("Input Error", "Task cannot be empty.")

    def delete_task(self) -> None:
        try:
            index = self.listbox.curselection()[0]
            del self.tasks[index]
            self.update_listbox()
        except IndexError:
            messagebox.showwarning("Select Error", "Please select a task to delete.")

    def update_listbox(self) -> None:
        self.listbox.delete(0, tk.END)
        for task_data in self.tasks:
            display = task_data["task"]
            if task_data["subtasks"]:
                display += f" [{len(task_data['subtasks'])} subtasks]"
            self.listbox.insert(tk.END, display)

    def set_timer(self) -> None:
        if self.timer_running:
            messagebox.showinfo("Timer", "A timer is already running.")
            return
        minutes = simpledialog.askinteger("Timer", "Set countdown (in minutes):")
        if minutes and minutes > 0:
            self.remaining_time = minutes * 60
            self.timer_running = True
            threading.Thread(target=self.countdown, daemon=True).start()

    def _update_timer_label(self, mins: int, secs: int) -> None:
        self.timer_label.config(text=f"Timer: {mins:02}:{secs:02}")

    def _timer_finished(self) -> None:
        self.timer_label.config(text="Timer: 00:00")
        self.timer_running = False
        messagebox.showinfo("Time's Up", "Timer finished!")

    def countdown(self) -> None:
        while self.remaining_time > 0 and self.timer_running:
            mins, secs = divmod(self.remaining_time, 60)
            # Ensure UI updates occur on the Tk main thread
            self.root.after(0, self._update_timer_label, mins, secs)
            time.sleep(1)
            self.remaining_time -= 1

        if self.remaining_time == 0 and self.timer_running:
            # Reset and notify on the main thread
            self.root.after(0, self._timer_finished)

    def _resize_image(self, image: Image.Image, width: int, height: int) -> Image.Image:
        # Pillow 10+ deprecates Image.ANTIALIAS; use Resampling.LANCZOS if available
        try:
            resample = Image.Resampling.LANCZOS  # type: ignore[attr-defined]
        except Exception:
            resample = Image.ANTIALIAS  # fallback for older Pillow
        return image.resize((max(1, width), max(1, height)), resample)

    def change_wallpaper(self) -> None:
        file_path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png *.jpg *.jpeg *.bmp")])
        if file_path:
            try:
                image = Image.open(file_path)
                width = self.root.winfo_width()
                height = self.root.winfo_height()
                if width <= 1 or height <= 1:
                    # If window not yet laid out, use a sensible default
                    width, height = 600, 600
                image = self._resize_image(image, width, height)
                # Lazy import ImageTk to avoid importing tkinter at module load time
                from PIL import ImageTk  # noqa: WPS433 (local import intentional)
                self.wallpaper_img = ImageTk.PhotoImage(image)
                self.background_label.config(image=self.wallpaper_img)
                self.background_label.lower()  # Set behind widgets
            except Exception as e:
                messagebox.showerror("Error", f"Failed to set wallpaper: {e}")

    def add_subtasks(self) -> None:
        try:
            index = self.listbox.curselection()[0]
        except IndexError:
            messagebox.showwarning("Select Error", "Please select a task.")
            return

        subtasks_str = simpledialog.askstring("Subtasks", "Enter subtasks separated by commas:")
        if subtasks_str:
            subtasks = [s.strip() for s in subtasks_str.split(",") if s.strip()]
            self.tasks[index]["subtasks"].extend(subtasks)
            self.update_listbox()

    def set_reminder(self) -> None:
        try:
            index = self.listbox.curselection()[0]
        except IndexError:
            messagebox.showwarning("Select Error", "Please select a task.")
            return

        minutes = simpledialog.askinteger("Reminder", "Remind me in how many minutes?")
        if minutes and minutes > 0:
            task_name = self.tasks[index]["task"]
            threading.Thread(target=self.reminder_countdown, args=(task_name, minutes * 60), daemon=True).start()

    def _show_reminder(self, task: str) -> None:
        messagebox.showinfo("Reminder", f"Reminder for task: {task}")

    def reminder_countdown(self, task: str, seconds: int) -> None:
        time.sleep(seconds)
        # Show messagebox on the main thread
        self.root.after(0, self._show_reminder, task)

    def save_tasks(self) -> None:
        file_path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if file_path:
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(self.tasks, f, ensure_ascii=False, indent=2)
                messagebox.showinfo("Saved", "Tasks saved successfully.")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save: {e}")

    def load_tasks(self) -> None:
        file_path = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    self.tasks = json.load(f)
                self.update_listbox()
                messagebox.showinfo("Loaded", "Tasks loaded successfully.")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load: {e}")


if __name__ == "__main__":  # pragma: no cover
    # If Tk isn't available (module missing) or if no display is present,
    # run gracefully without raising an error so CI/headless envs pass.
    if tk is None:
        print("tkinter is not available in this environment; skipping GUI launch.")
    else:
        try:
            root = tk.Tk()
        except Exception as e:
            print(f"GUI cannot start (likely headless: {e}); skipping GUI launch.")
        else:
            app = ToDoApp(root)
            root.geometry("600x600")
            root.mainloop()

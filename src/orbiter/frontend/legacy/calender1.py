import tkinter as tk
from tkinter import ttk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk


class ChartPage(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=15)

        ttk.Label(self, text="Task Analytics", font=("Segoe UI", 14, "bold")).pack(
            pady=(0, 10)
        )

        # 1. Create a Matplotlib Figure (avoid plt.subplots() in Tkinter apps)
        self.fig = Figure(figsize=(5.5, 3.5), dpi=100)
        self.ax = self.fig.add_subplot(111)

        # 2. Embed the Figure into a Tkinter Canvas widget
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill="both", expand=True)

        # 3. Optional: Add the interactive zoom/pan/save toolbar
        toolbar = NavigationToolbar2Tk(self.canvas, self, pack_toolbar=False)
        toolbar.update()
        toolbar.pack(fill="x", pady=(5, 0))

        # Button to test updating the chart dynamically
        ttk.Button(self, text="Refresh Data", command=self.plot_sample_data).pack(pady=10)

        # Draw initial chart
        self.plot_sample_data()

    def plot_sample_data(self):
        # Clear previous plot before redrawing
        self.ax.clear()

        categories = ["Mon", "Tue", "Wed", "Thu", "Fri"]
        completed_tasks = [4, 7, 5, 9, 6]

        self.ax.bar(categories, completed_tasks, color="#3b82f6")
        self.ax.set_title("Completed Tasks This Week")
        self.ax.set_ylabel("Tasks")
        self.ax.set_ylim(0, 12)

        # Tell Tkinter to render the updated figure
        self.canvas.draw()


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Tkinter + Matplotlib")
    root.geometry("650x500")

    page = ChartPage(root)
    page.pack(fill="both", expand=True)

    root.mainloop()

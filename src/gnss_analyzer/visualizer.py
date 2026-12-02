"""Optional plots retain only the observations needed for visualization."""
from datetime import timezone
from math import cos, radians
from .parsing import number


class TrackPlots:
    filenames = ("trajectory.png", "speed.png")

    def __init__(self):
        self.raw_xy = []
        self.accepted_xy = []
        self.rejected_xy = []
        self.accepted_speeds = []
        self.rejected_speeds = []
        self.unplottable_speed = 0

    def add(self, row, point, reasons):
        if point.has_position:
            xy = point.longitude, point.latitude
            self.raw_xy.append(xy)
            (self.rejected_xy if reasons else self.accepted_xy).append(xy)
        else:
            self.raw_xy.append((float("nan"), float("nan")))
        speed = number(row.get("speed_kmh"))
        if point.timestamp is not None and speed is not None:
            series = self.rejected_speeds if reasons else self.accepted_speeds
            series.append((point.timestamp, speed))
        else:
            self.unplottable_speed += 1

    def save(self, folder):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.dates import DateFormatter

        def axes_values(pairs):
            return zip(*pairs) if pairs else ([], [])

        fig, ax = plt.subplots(figsize=(8, 5), layout="constrained")
        try:
            ax.plot(*axes_values(self.raw_xy), color="0.65", lw=1, label="Raw positions")
            ax.plot(*axes_values(self.accepted_xy), color="#176b79", lw=1.1, label="Accepted track")
            ax.scatter(*axes_values(self.rejected_xy), color="#b23720", marker="x", s=28,
                       label="Rejected position", zorder=3)
            if self.accepted_xy:
                latitude = sum(y for _, y in self.accepted_xy) / len(self.accepted_xy)
                ax.set_aspect(1 / max(0.01, cos(radians(latitude))))
            ax.set(title="Raw and filtered trajectory", xlabel="Longitude (°)", ylabel="Latitude (°)")
            ax.ticklabel_format(useOffset=False)
            ax.legend()
            ax.grid(alpha=0.2)
            fig.savefig(folder / self.filenames[0], dpi=150)
        finally:
            plt.close(fig)

        fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
        try:
            ax.plot(*axes_values(self.accepted_speeds), color="#176b79", lw=1,
                    label="Accepted measurement")
            ax.scatter(*axes_values(self.rejected_speeds), marker="x", color="#b23720",
                       s=25, label="Rejected measurement", zorder=3)
            ax.set(title="Recorded speed over time", xlabel="Time (UTC)", ylabel="Recorded speed (km/h)")
            ax.xaxis.set_major_formatter(DateFormatter("%H:%M:%S", tz=timezone.utc))
            ax.legend()
            ax.grid(alpha=0.2)
            fig.autofmt_xdate()
            fig.text(0.01, 0.01, f"Missing or invalid time/speed: {self.unplottable_speed} rows",
                     fontsize=8)
            fig.savefig(folder / self.filenames[1], dpi=150, bbox_inches="tight")
        finally:
            plt.close(fig)

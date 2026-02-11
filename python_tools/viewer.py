#!/usr/bin/env python3
"""
Dynamic Grid Viewer for EpiSim

Real-time heatmap animation with play/pause controls and metrics visualization.
"""

import sys
import numpy as np
import pyqtgraph as pg
from PyQt5 import QtWidgets, QtCore
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QPushButton, QSlider, QLabel, QFileDialog)
from PyQt5.QtCore import QTimer
import argparse
import os

class EpiSimViewer(QMainWindow):
    def __init__(self, snapshots_file, metrics_file, snapshot_interval=10):
        super().__init__()
        
        self.snapshot_interval = snapshot_interval
        self.current_frame = 0
        self.playing = False
        self.playback_speed = 50  # ms between frames
        
        # Load data
        self.load_snapshots(snapshots_file)
        self.load_metrics(metrics_file)
        
        self.init_ui()
        self.setup_timer()
        
        # Display first frame
        self.update_display()
    
    def load_snapshots(self, filename):
        """Load binary snapshot data"""
        print(f"Loading snapshots from {filename}...")
        
        # Read entire file
        data = np.fromfile(filename, dtype=np.uint8)
        
        # Infer grid dimensions (assume square grid for now)
        total_size = len(data)
        
        # Try common sizes
        for size in [256, 200, 512, 128, 64]:
            cells_per_frame = size * size
            if total_size % cells_per_frame == 0:
                self.grid_width = size
                self.grid_height = size
                self.num_frames = total_size // cells_per_frame
                break
        else:
            raise ValueError(f"Cannot infer grid dimensions from file size {total_size}")
        
        # Reshape into frames
        self.snapshots = data.reshape((self.num_frames, self.grid_height, self.grid_width))
        
        print(f"  Grid: {self.grid_width}x{self.grid_height}")
        print(f"  Frames: {self.num_frames}")
        print(f"  Total cells: {total_size:,}")
    
    def load_metrics(self, filename):
        """Load CSV metrics"""
        print(f"Loading metrics from {filename}...")
        
        self.metrics = {}
        with open(filename, 'r') as f:
            header = f.readline().strip().split(',')
            
            for col in header:
                self.metrics[col] = []
            
            for line in f:
                values = line.strip().split(',')
                for col, val in zip(header, values):
                    self.metrics[col].append(int(val))
        
        print(f"  Timesteps: {len(self.metrics['t'])}")
    
    def init_ui(self):
        """Initialize UI components"""
        self.setWindowTitle(f'EpiSim Viewer - {self.grid_width}x{self.grid_height}')
        self.setGeometry(100, 100, 1400, 800)
        
        # Main widget and layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QHBoxLayout()
        main_widget.setLayout(layout)
        
        # Left panel: Grid viewer
        left_panel = QVBoxLayout()
        
        # Create graphics view for heatmap
        self.graphics_view = pg.GraphicsLayoutWidget()
        self.plot_item = self.graphics_view.addPlot()
        self.plot_item.setAspectLocked(True)
        self.plot_item.hideAxis('left')
        self.plot_item.hideAxis('bottom')
        
        # Image item for heatmap
        self.image_item = pg.ImageItem()
        self.plot_item.addItem(self.image_item)
        
        # Color map: S=blue, I=red, R=green
        self.setup_colormap()
        
        left_panel.addWidget(self.graphics_view)
        
        # Controls
        controls_layout = QHBoxLayout()
        
        self.play_button = QPushButton('Play')
        self.play_button.clicked.connect(self.toggle_play)
        controls_layout.addWidget(self.play_button)
        
        self.step_back_button = QPushButton('◀')
        self.step_back_button.clicked.connect(self.step_back)
        controls_layout.addWidget(self.step_back_button)
        
        self.step_forward_button = QPushButton('▶')
        self.step_forward_button.clicked.connect(self.step_forward)
        controls_layout.addWidget(self.step_forward_button)
        
        self.frame_label = QLabel(f'Frame: 0 / {self.num_frames - 1}')
        controls_layout.addWidget(self.frame_label)
        
        self.time_label = QLabel('Time: 0')
        controls_layout.addWidget(self.time_label)
        
        controls_layout.addStretch()
        
        # Speed slider
        speed_label = QLabel('Speed:')
        controls_layout.addWidget(speed_label)
        
        self.speed_slider = QSlider(QtCore.Qt.Horizontal)
        self.speed_slider.setMinimum(1)
        self.speed_slider.setMaximum(500)
        self.speed_slider.setValue(50)
        self.speed_slider.valueChanged.connect(self.update_speed)
        controls_layout.addWidget(self.speed_slider)
        
        left_panel.addLayout(controls_layout)
        
        # Frame slider
        self.frame_slider = QSlider(QtCore.Qt.Horizontal)
        self.frame_slider.setMinimum(0)
        self.frame_slider.setMaximum(self.num_frames - 1)
        self.frame_slider.setValue(0)
        self.frame_slider.valueChanged.connect(self.on_slider_change)
        left_panel.addWidget(self.frame_slider)
        
        layout.addLayout(left_panel, 2)
        
        # Right panel: Metrics plots
        right_panel = QVBoxLayout()
        
        # SEIR plot
        self.sir_plot = pg.PlotWidget(title="SEIR Dynamics")
        self.sir_plot.setLabel('left', 'Count')
        self.sir_plot.setLabel('bottom', 'Time')
        self.sir_plot.addLegend()
        
        self.s_curve = self.sir_plot.plot(
            self.metrics['t'], self.metrics['S'], 
            pen=pg.mkPen('b', width=2), name='Susceptible'
        )
        self.i_curve = self.sir_plot.plot(
            self.metrics['t'], self.metrics['I'], 
            pen=pg.mkPen('r', width=2), name='Infected'
        )
        self.r_curve = self.sir_plot.plot(
            self.metrics['t'], self.metrics['R'], 
            pen=pg.mkPen('g', width=2), name='Recovered'
        )
        
        # Add E curve if data exists
        if 'E' in self.metrics and max(self.metrics['E']) > 0:
            self.e_curve = self.sir_plot.plot(
                self.metrics['t'], self.metrics['E'], 
                pen=pg.mkPen('y', width=2), name='Exposed'
            )
        else:
            self.e_curve = None
        
        # Cursor line
        self.sir_cursor = pg.InfiniteLine(
            pos=0, angle=90, pen=pg.mkPen('y', width=2, style=QtCore.Qt.DashLine)
        )
        self.sir_plot.addItem(self.sir_cursor)
        
        right_panel.addWidget(self.sir_plot)
        
        # New infections plot
        self.new_inf_plot = pg.PlotWidget(title="New Infections")
        self.new_inf_plot.setLabel('left', 'Count')
        self.new_inf_plot.setLabel('bottom', 'Time')
        
        self.new_inf_curve = self.new_inf_plot.plot(
            self.metrics['t'], self.metrics['new_infections'],
            pen=pg.mkPen('r', width=2)
        )
        
        self.new_inf_cursor = pg.InfiniteLine(
            pos=0, angle=90, pen=pg.mkPen('y', width=2, style=QtCore.Qt.DashLine)
        )
        self.new_inf_plot.addItem(self.new_inf_cursor)
        
        right_panel.addWidget(self.new_inf_plot)
        
        # Stats panel
        stats_widget = QWidget()
        stats_layout = QVBoxLayout()
        stats_widget.setLayout(stats_layout)
        
        self.stats_label = QLabel()
        self.stats_label.setStyleSheet("font-size: 12pt; padding: 10px;")
        stats_layout.addWidget(self.stats_label)
        
        right_panel.addWidget(stats_widget)
        
        layout.addLayout(right_panel, 1)
    
    def setup_colormap(self):
        """Setup custom colormap for states"""
        # Colors: S=blue, I=red, R=green, E=yellow
        colors = np.array([
            [100, 100, 255],  # Susceptible - blue
            [255, 50, 50],    # Infected - red
            [50, 255, 50],    # Recovered - green
            [255, 255, 50],   # Exposed - yellow
        ], dtype=np.uint8)
        
        self.colormap = colors
    
    def setup_timer(self):
        """Setup animation timer"""
        self.timer = QTimer()
        self.timer.timeout.connect(self.animate_step)
    
    def update_display(self):
        """Update display for current frame"""
        # Get snapshot data
        frame_data = self.snapshots[self.current_frame]
        
        # Convert to RGB using colormap
        rgb_frame = self.colormap[frame_data]
        
        # Update image (transpose for correct orientation)
        self.image_item.setImage(rgb_frame.transpose(1, 0, 2))
        
        # Update labels
        timestep = self.current_frame * self.snapshot_interval
        self.frame_label.setText(f'Frame: {self.current_frame} / {self.num_frames - 1}')
        self.time_label.setText(f'Time: {timestep}')
        
        # Update cursors
        self.sir_cursor.setPos(timestep)
        self.new_inf_cursor.setPos(timestep)
        
        # Update stats
        if timestep < len(self.metrics['t']):
            S = self.metrics['S'][timestep]
            I = self.metrics['I'][timestep]
            R = self.metrics['R'][timestep]
            E = self.metrics['E'][timestep] if 'E' in self.metrics else 0
            new_inf = self.metrics['new_infections'][timestep]
            
            total = S + I + R + E
            
            stats_text = f"""
            <b>Current Statistics</b><br>
            <font color='blue'>Susceptible: {S:,} ({100*S/total:.1f}%)</font><br>
            <font color='red'>Infected: {I:,} ({100*I/total:.1f}%)</font><br>
            <font color='green'>Recovered: {R:,} ({100*R/total:.1f}%)</font><br>
            """
            
            if E > 0:
                stats_text += f"<font color='yellow'>Exposed: {E:,} ({100*E/total:.1f}%)</font><br>"
            
            stats_text += f"<br>New Infections: {new_inf:,}"
            
            self.stats_label.setText(stats_text)
    
    def toggle_play(self):
        """Toggle play/pause"""
        if self.playing:
            self.playing = False
            self.play_button.setText('Play')
            self.timer.stop()
        else:
            self.playing = True
            self.play_button.setText('Pause')
            self.timer.start(self.playback_speed)
    
    def animate_step(self):
        """Advance one frame during playback"""
        if self.current_frame < self.num_frames - 1:
            self.current_frame += 1
            self.frame_slider.setValue(self.current_frame)
            self.update_display()
        else:
            # Loop or stop
            self.toggle_play()
    
    def step_forward(self):
        """Step forward one frame"""
        if self.current_frame < self.num_frames - 1:
            self.current_frame += 1
            self.frame_slider.setValue(self.current_frame)
            self.update_display()
    
    def step_back(self):
        """Step back one frame"""
        if self.current_frame > 0:
            self.current_frame -= 1
            self.frame_slider.setValue(self.current_frame)
            self.update_display()
    
    def on_slider_change(self, value):
        """Handle slider movement"""
        self.current_frame = value
        self.update_display()
    
    def update_speed(self, value):
        """Update playback speed"""
        self.playback_speed = 501 - value  # Inverse for intuitive control
        if self.playing:
            self.timer.setInterval(self.playback_speed)

def main():
    parser = argparse.ArgumentParser(description='EpiSim Viewer')
    parser.add_argument('snapshots', nargs='?', default='output/snapshots.bin',
                       help='Snapshots binary file')
    parser.add_argument('metrics', nargs='?', default='output/metrics.csv',
                       help='Metrics CSV file')
    parser.add_argument('--snapshot-interval', type=int, default=10,
                       help='Snapshot interval (timesteps between frames)')
    
    args = parser.parse_args()
    
    # Check if files exist
    if not os.path.exists(args.snapshots):
        print(f"Error: Snapshots file not found: {args.snapshots}")
        sys.exit(1)
    
    if not os.path.exists(args.metrics):
        print(f"Error: Metrics file not found: {args.metrics}")
        sys.exit(1)
    
    # Create Qt application
    app = QtWidgets.QApplication(sys.argv)
    viewer = EpiSimViewer(args.snapshots, args.metrics, args.snapshot_interval)
    viewer.show()
    
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()

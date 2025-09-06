from queue import Queue
import tkinter as tk
from tkinter import ttk, messagebox
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import time
import threading
from binance.client import Client
from datetime import datetime, timedelta
import os
import ta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import json
import requests
import socket
import ssl
import math


class CryptoBot:
    def __init__(self, root):
        self.root = root  # Add this line first
        self.root.title("CryptoBot Trading System testing")
        self.root.geometry("1200x800")
        # Initialize all variables first

        
        # Initialize after IDs as None instead of True
        self.price_update_after_id = None
        self.graph_update_after_id = None

        # Trading data
        # Track sold coins
        self.running = False
        self.check_parameter_button = False
        self.active_trades = {}
        self.coin_data = {}
        self.top_coins = []
        self.sold_coins = set()
        
        self.buying_enabled = False
            # Don't start updates immediately, wait for user action
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.free_usdt = tk.StringVar(value="0")
        self.usdt_in_trade = tk.StringVar(value="0")
        self.days_to_analyze = tk.StringVar(value="3")
        self.x_factor = tk.StringVar(value="5")
        self.last_candels = tk.StringVar(value="5")
        self.price_change_threshold = tk.StringVar(value="10")
        self.sell_lower_top = tk.StringVar(value="5")
        self.sell_lower_buy = tk.StringVar(value="5")
        self.top_coin_allocation = tk.StringVar(value="20")
        self.start_price_updates()
        self.update_graph_timer()
        
            # Add Plan B time limit parameter
        self.plan_b_time_limit = tk.StringVar(value="8")  # Default 8 hours
        
        # Initialize email configuration variables
        self.email_enabled = tk.BooleanVar(value=False)
        self.notification_email = tk.StringVar(value="")
        self.smtp_server = "smtp.gmail.com"  # Change to your Ozeki server IP if not on same machine
        self.smtp_port = 587  # Default Ozeki SMTP port
        self.smtp_username = tk.StringVar(value="")
        self.smtp_password = tk.StringVar(value="")
        
        # Initialize trading related variables
        self.status_labels = {}
        self.trade_history = []
        self.coin_allocations = {
            "coin1": tk.StringVar(value="100"),
            "coin2": tk.StringVar(value="0"),
            "coin3": tk.StringVar(value="0"),
            "coin4": tk.StringVar(value="0")
        }
        
        # Add coin names dictionary
        self.coin_names = {
            "coin1": tk.StringVar(value=""),
            "coin2": tk.StringVar(value=""),
            "coin3": tk.StringVar(value=""),
            "coin4": tk.StringVar(value="")
        }
        
        # Initialize USDT value and price labels
        self.usdt_values = {}  # Will be populated in setup_gui
        self.price_labels = {}  # Will be populated in setup_gui
        
        
        # Load API keys but don't update balance
        self.load_saved_api_keys()
        
        # Fetch USDT balance from API
        self.available_usdt = self.update_account_balance()
        
        # # Initialize testnet mode
        # self.using_testnet = True
        
        # Add price update interval
        self.price_update_interval = 60000  # 1 minute in milliseconds
        
        # Add volume interval variable
        self.volume_interval = tk.StringVar(value="5 minutes")  # Default 5 minutes
        self.interval_options = {
            "1 minute": Client.KLINE_INTERVAL_1MINUTE,
            "5 minutes": Client.KLINE_INTERVAL_5MINUTE,
            "15 minutes": Client.KLINE_INTERVAL_15MINUTE,
            "30 minutes": Client.KLINE_INTERVAL_30MINUTE,
            "1 hour": Client.KLINE_INTERVAL_1HOUR,
            "4 hours": Client.KLINE_INTERVAL_4HOUR,
            "1 day": Client.KLINE_INTERVAL_1DAY,
            "1 week": Client.KLINE_INTERVAL_1WEEK,
            "1 MONTH": Client.KLINE_INTERVAL_1MONTH,
        }
        
        self.selling_plan = tk.StringVar(value="Plan A")  # Default selling plan
        self.plan_b_price_increase = tk.StringVar(value="10")  # % increase for Plan B
        self.plan_b_stop_loss = tk.StringVar(value="5")  # % stop loss for Plan B
        self.plan_c_duration = tk.StringVar(value="2")  # Duration in hours for Plan C
        self.plan_c_initial_drop = tk.StringVar(value="20")  # % drop for initial 2 hours in Plan C
        self.plan_c_later_drop = tk.StringVar(value="5")  # % drop after 2 hours in Plan C
        
        # Initialize previous x_factors dictionary
        self.previous_x_factors = {}
        
        # Setup GUI after all variables are initialized
        self.setup_gui()
        
        # Start price updates
        self.start_price_updates()
        
    def show_monitoring_window(self):
        """Create and show monitoring window"""
        try:
            # Check if the monitoring window is already open
            if hasattr(self, 'monitoring_window') and self.monitoring_window is not None and self.monitoring_window.winfo_exists():
                self.log_activity("Monitoring window is already open.")
                return
            
            # Load trade history first
            self.load_trade_data()
            
            # Create new window
            self.monitoring_window = tk.Toplevel(self.root)
            self.monitoring_window.title("Bot Monitoring")
            self.monitoring_window.geometry("800x600")
            
            # Add notebook for tabbed interface
            notebook = ttk.Notebook(self.monitoring_window)
            notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
            
            # Activity Log tab
            log_frame = ttk.Frame(notebook)
            notebook.add(log_frame, text="Activity Log")
            
            # Create log text widget with scrollbar
            log_scroll = ttk.Scrollbar(log_frame)
            log_scroll.pack(side=tk.RIGHT, fill=tk.Y)
            
            self.log_text = tk.Text(log_frame, wrap=tk.WORD, height=20,
                                   yscrollcommand=log_scroll.set)
            self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
            log_scroll.config(command=self.log_text.yview)
            
            # Statistics tab
            stats_frame = ttk.Frame(notebook)
            notebook.add(stats_frame, text="Statistics")
            
            # Add statistics labels
            stats_labels = {
                "Running Time": "00:00:00",
                "Total Trades": "0",
                "Success Rate": "0%",
                "Total Profit": "0 USDT",
                "Active Trades": "0",
                "API Status": "Connected"
            }
            
            for i, (key, value) in enumerate(stats_labels.items()):
                ttk.Label(stats_frame, text=f"{key}:").grid(row=i, column=0, padx=5, pady=5, sticky='w')
                label = ttk.Label(stats_frame, text=value)
                label.grid(row=i, column=1, padx=5, pady=5, sticky='w')
                self.status_labels[key] = label
            
            # Current Trades tab
            trades_frame = ttk.Frame(notebook)
            notebook.add(trades_frame, text="Current Trades")
            
            # Create trades table
            columns = (
                "Symbol", "Buy Time", "Entry Price", "Current Price", "Highest Price",
                "Profit/Loss", "Profit %" , "Duration"
                )
            self.monitor_table = ttk.Treeview(trades_frame, columns=columns, show='headings')
            
                # Configure columns with proper widths and headings
            column_widths = {
                "Symbol": 100,
                "Buy Time":100,
                "Entry Price": 100,
                "Current Price": 100,
                "Highest Price": 100,
                "Profit/Loss": 100,
                "Profit %": 80,
                "Duration": 100
            }

            for col in columns:
                self.monitor_table.heading(col, text=col)
                self.monitor_table.column(col, width=column_widths.get(col, 100))

            # Set monitor_columns_configured flag
            self.monitor_columns_configured = True

            trade_scroll = ttk.Scrollbar(trades_frame, orient="vertical", 
                                        command=self.monitor_table.yview)
            trade_scroll.pack(side=tk.RIGHT, fill=tk.Y)
            self.monitor_table.configure(yscrollcommand=trade_scroll.set)
            self.monitor_table.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
            

                # Add Active Trade Data tab
            active_trade_frame = ttk.Frame(notebook)
            notebook.add(active_trade_frame, text="Active Trade Data")
            
            # Create trade data table
            columns = (
                "Symbol", "Entry Time", "Current Time", "Duration",
                "Buy Price", "Current Price", "Highest Price",
                "Price Change %", "Stop Loss", "Take Profit",
                "Quantity", "USDT Value", "Unrealized P/L"
            )
            
            self.active_trade_table = ttk.Treeview(active_trade_frame, columns=columns, show='headings')
            
            # Configure columns
            column_widths = {
                "Symbol": 80,
                "Entry Time": 100,
                "Current Time": 100,
                "Duration": 80,
                "Buy Price": 100,
                "Current Price": 100,
                "Highest Price": 100,
                "Price Change %": 100,
                "Stop Loss": 100,
                "Take Profit": 100,
                "Quantity": 100,
                "USDT Value": 100,
                "Unrealized P/L": 100
            }
            
            for col in columns:
                self.active_trade_table.heading(col, text=col)
                self.active_trade_table.column(col, width=column_widths[col])
            
            # Add scrollbar
            trade_scroll = ttk.Scrollbar(active_trade_frame, orient="vertical", 
                                    command=self.active_trade_table.yview)
            trade_scroll.pack(side=tk.RIGHT, fill=tk.Y)
            self.active_trade_table.configure(yscrollcommand=trade_scroll.set)
            self.active_trade_table.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
            
            self.update_active_trade_data()

        

            # Trade History tab
            history_frame = ttk.Frame(notebook)
            notebook.add(history_frame, text="Trade History")
            
            # Create trade history table
            history_columns = ("Date", "Symbol", "Buy Price", "Sell Price", "Quantity", "Profit/Loss")
            self.history_table = ttk.Treeview(history_frame, columns=history_columns, show='headings')
            
            # Configure columns
            for col in history_columns:
                self.history_table.heading(col, text=col)
                if col in ["Date", "Symbol"]:
                    self.history_table.column(col, width=120)
                elif col in ["Buy Price", "Sell Price"]:
                    self.history_table.column(col, width=100)
                elif col == "Quantity":
                    self.history_table.column(col, width=100)
                else:
                    self.history_table.column(col, width=100)
            
            # Add scrollbar for history table
            history_scroll = ttk.Scrollbar(history_frame, orient="vertical", 
                                         command=self.history_table.yview)
            history_scroll.pack(side=tk.RIGHT, fill=tk.Y)
            self.history_table.configure(yscrollcommand=history_scroll.set)
            self.history_table.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
            
            # Prevent multiple windows
            self.monitor_button.configure(state=tk.DISABLED)
            
            # Start continuous updates for the monitoring window
            self.start_monitoring_updates()
            
            # Re-enable button when window is closed
            def on_closing():
                self.monitor_button.configure(state=tk.NORMAL)
                self.monitoring_window.withdraw()
                self.monitoring_window = None   # Reset the monitoring_window attribute
                # self.monitoring_window = None  # Reset the monitoring_window attribute
                self.monitor_columns_configured = False  # Reset the configuration flag
                self.update_active_trade_dropdown()  # Refresh the dropdown after closing the window
                self.log_activity("Monitoring window closed. Bot continues running.")
            
            self.monitoring_window.protocol("WM_DELETE_WINDOW", on_closing)
            
            # Load initial trade history
            self.update_trade_history_table()
            self.update_monitoring()  # Add this line to update current trades immediately
            # Log success message
            self.log_activity("Monitoring window opened successfully")
            
        except Exception as e:
            error_msg = f"Error opening monitoring window: {str(e)}"
            self.log_activity(error_msg)
            messagebox.showerror("Error", error_msg)

    def start_monitoring_updates(self):
        """Start continuous updates for the monitoring window"""
        if hasattr(self, 'monitoring_window') and self.monitoring_window and self.monitoring_window.winfo_exists():
            # Update monitoring data
            self.update_monitoring()
            self.update_active_trade_dropdown()  # Update active trade dropdown
            # Update trade history table
            self.update_trade_history_table()
            # Schedule next update in 1000 milliseconds (1 second)
            self.monitoring_window.after(1000, self.start_monitoring_updates)

    def log_activity(self, message):
        """Add message to log with timestamp"""
        if hasattr(self, 'log_text'):
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
            
    def update_monitoring(self):
        """Update monitoring window statistics"""
        try:
            # Update Statistics
            if hasattr(self, 'status_labels'):
                # Calculate running time
                if hasattr(self, 'start_time'):
                    running_time = datetime.now() - self.start_time
                    hours = running_time.seconds // 3600
                    minutes = (running_time.seconds % 3600) // 60
                    seconds = running_time.seconds % 60
                    time_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
                    self.status_labels["Running Time"].config(text=time_str)

                # Calculate total trades (completed + active)
                total_trades = len(self.trade_history) + len(self.active_trades)
                self.status_labels["Total Trades"].config(text=str(total_trades))

                # Calculate success rate
                if self.trade_history:
                    profitable_trades = sum(1 for trade in self.trade_history if float(trade['profit']) > 0)
                    success_rate = (profitable_trades / len(self.trade_history)) * 100
                    self.status_labels["Success Rate"].config(text=f"{success_rate:.2f}%")
                else:
                    self.status_labels["Success Rate"].config(text="0%")

                # Calculate total profit (realized + unrealized)
                realized_profit = sum(float(trade['profit']) for trade in self.trade_history)
                unrealized_profit = 0
                
                 # Calculate unrealized profit only for trades with current price
                for symbol, trade in self.active_trades.items():
                    if 'current_price' in trade and 'buy_price' in trade and 'quantity' in trade:
                        unrealized_profit += (trade['current_price'] - trade['buy_price']) * trade['quantity']

                total_profit = realized_profit + unrealized_profit
                self.status_labels["Total Profit"].config(text=f"{total_profit:+.2f} USDT")

                # Update active trades count
                self.status_labels["Active Trades"].config(text=str(len(self.active_trades)))

                # Update API status
                try:
                    self.client.ping()
                    self.status_labels["API Status"].config(text="Connected", foreground="green")
                except:
                    self.status_labels["API Status"].config(text="Disconnected", foreground="red")

            if hasattr(self, 'monitor_table') and self.monitor_table:
                # Clear existing items
                for item in self.monitor_table.get_children():
                    self.monitor_table.delete(item)

                # Filter out trades with zero quantity
                valid_trades = {
                symbol: trade for symbol, trade in self.active_trades.items()
                if (trade.get('quantity', 0) > 0.00000001 and  # Minimum quantity threshold
                    trade.get('current_price') is not None and  # Ensure current price is available
                    trade.get('current_price', 0) * trade.get('quantity', 0) >= 1)  # Minimum 1 USDT value
            }


                for symbol, trade in valid_trades.items():
                    try:
                        # current_price = trade.get('current_price')
                        # if not current_price:
                        #     continue
                            
                        # Format buy time
                        buy_time = trade.get('entry_time', datetime.now()).strftime('%H:%M:%S')
                        
                        profit = (trade['current_price'] - trade['buy_price']) * trade['quantity']
                        profit_percentage = ((trade['current_price'] - trade['buy_price']) / trade['buy_price']) * 100
                        duration = datetime.now() - trade.get('entry_time', datetime.now())
                        
                        # Format duration
                        hours = duration.seconds // 3600
                        minutes = (duration.seconds % 3600) // 60
                        seconds = duration.seconds % 60
                        duration_str = f"{hours}h {minutes}m {seconds}s"

                        # Insert into table
                        item_id = self.monitor_table.insert('', 'end', values=(
                            symbol,
                            buy_time,
                            f"{trade['buy_price']:.8f}",
                            f"{trade['current_price']:.8f}",
                            f"{trade.get('highest_price', trade['buy_price']):.8f}",
                            f"{profit:.2f}",
                            f"{profit_percentage:+.2f}%",
                            duration_str
                        ))

                        # Color code based on profit/loss
                        if profit > 0:
                            self.monitor_table.tag_configure(f'profit_{symbol}', foreground='green')
                            self.monitor_table.item(item_id, tags=(f'profit_{symbol}',))
                        else:
                            self.monitor_table.tag_configure(f'loss_{symbol}', foreground='red')
                            self.monitor_table.item(item_id, tags=(f'loss_{symbol}',))

                    except Exception as e:
                        self.log_activity(f"Error updating monitoring for {symbol}: {str(e)}")
                        continue

        except Exception as e:
            self.log_activity(f"Error in update_monitoring: {str(e)}")

    def update_active_trade_data(self):
        """Update active trade data table with new data at top while preserving history"""
        try:
            if hasattr(self, 'active_trade_table'):
                # Store existing items
                existing_items = {}
                for item in self.active_trade_table.get_children():
                    values = self.active_trade_table.item(item)['values']
                    symbol = values[0]  # Symbol is first column
                    existing_items[symbol] = {
                        'values': values,
                        'tags': self.active_trade_table.item(item)['tags']
                    }
            
                # Get current time
                current_time = datetime.now()
            
                # Add new/updated trades at top
                for symbol, trade in self.active_trades.items():
                    try:
                        current_price = trade.get('current_price', 0)
                        buy_price = trade['buy_price']
                        quantity = trade['quantity']
                        entry_time = trade.get('entry_time', current_time)
                        highest_price = trade.get('highest_price', buy_price)
                    
                        # Calculate metrics
                        duration = current_time - entry_time
                        hours = duration.seconds // 3600
                        minutes = (duration.seconds % 3600) // 60
                        seconds = duration.seconds % 60
                        duration_str = f"{hours}h {minutes}m {seconds}s"
                    
                        price_change = ((current_price - buy_price) / buy_price) * 100
                        usdt_value = quantity * current_price
                        unrealized_pl = (current_price - buy_price) * quantity
                    
                        # Calculate stop loss and take profit based on plan
                        if self.selling_plan.get() == "Plan A":
                            stop_loss = buy_price * (1 - float(self.sell_lower_buy.get()) / 100)
                            take_profit = highest_price * (1 - float(self.sell_lower_top.get()) / 100)
                        elif self.selling_plan.get() == "Plan B":
                            stop_loss = self.calculate_plan_b_stop_loss(buy_price, current_price, highest_price, float(self.plan_b_stop_loss.get()))
                            take_profit = buy_price * (1 + float(self.plan_b_price_increase.get()) / 100)
                        else:  # Plan C
                            if duration.seconds / 3600 <= float(self.plan_c_duration.get()):
                                stop_loss = highest_price * (1 - float(self.plan_c_initial_drop.get()) / 100)
                            else:
                                stop_loss = highest_price * (1 - float(self.plan_c_later_drop.get()) / 100)
                            take_profit = highest_price
                    
                        # Insert new data at top
                        item_id = self.active_trade_table.insert('', 0, values=(
                            symbol,
                            entry_time.strftime('%H:%M:%S'),
                            current_time.strftime('%H:%M:%S'),
                            duration_str,
                            f"{buy_price:.8f}",
                            f"{current_price:.8f}",
                            f"{highest_price:.8f}",
                            f"{price_change:+.2f}%",
                            f"{stop_loss:.8f}",
                            f"{take_profit:.8f}",
                            f"{quantity:.8f}",
                            f"{usdt_value:.2f}",
                            f"{unrealized_pl:+.2f}"
                        ))
                    
                        # Apply color coding
                        if unrealized_pl > 0:
                            self.active_trade_table.tag_configure(f'profit_{symbol}', foreground='green')
                            self.active_trade_table.item(item_id, tags=(f'profit_{symbol}',))
                        else:
                            self.active_trade_table.tag_configure(f'loss_{symbol}', foreground='red')
                            self.active_trade_table.item(item_id, tags=(f'loss_{symbol}',))
                    
                        # Remove from existing items since it's been updated
                        if symbol in existing_items:
                            del existing_items[symbol]
                        
                    except Exception as e:
                        self.log_activity(f"Error updating data for {symbol}: {str(e)}")
                        continue
            
                # Add back old items that weren't updated
                for symbol, item_data in existing_items.items():
                    item_id = self.active_trade_table.insert('', 'end', values=item_data['values'])
                    if item_data['tags']:
                        self.active_trade_table.item(item_id, tags=item_data['tags'])
                
                if self.running == True:
                # Schedule next update
                    if hasattr(self, 'monitoring_window') and self.monitoring_window.winfo_exists():
                        self.monitoring_window.after(1000, self.update_active_trade_data)
                
        except Exception as e:
            self.log_activity(f"Error updating active trade data: {str(e)}")

    def load_saved_api_keys(self):
        """Load saved API keys and email configuration"""
        try:
            # Ensure config.txt exists
            if not os.path.exists('config.txt'):
                with open('config.txt', 'w') as f:
                    f.write("")  # Create an empty config file

            if os.path.exists('config.txt'):
                with open('config.txt', 'r') as f:
                    lines = f.readlines()
                    for line in lines:
                        if line.startswith('API_KEY='):
                            self.api_key = line.split('=')[1].strip()
                        elif line.startswith('API_SECRET='):
                            self.api_secret = line.split('=')[1].strip()
                        elif line.startswith('EMAIL='):
                            self.notification_email.set(line.split('=')[1].strip())
                        elif line.startswith('SMTP_USER='):
                            self.smtp_username.set(line.split('=')[1].strip())
                        elif line.startswith('SMTP_PASS='):
                            self.smtp_password.set(line.split('=')[1].strip())
                        elif line.startswith('EMAIL_ENABLED='):
                            self.email_enabled.set(line.split('=')[1].strip() == 'True')

                if self.api_key and self.api_secret:
                    # Use testnet mode
                    self.client = Client(self.api_key, self.api_secret, testnet = True)
            else:
                self.api_key = ""
                self.api_secret = ""
                self.client = None

        except Exception as e:
            print(f"Error loading configuration: {e}")
            self.api_key = ""
            self.api_secret = ""
            self.client = None

    def save_api_keys(self):
        try:
            new_api_key = self.api_key_var.get()
            new_api_secret = self.api_secret_var.get()
            
            test_client = Client(new_api_key, new_api_secret)
            self.api_key = new_api_key
            self.api_secret = new_api_secret
            self.client = test_client
            
            with open('config.txt', 'w') as f:
                f.write(f"API_KEY={self.api_key}\nAPI_SECRET={self.api_secret}")
            
            messagebox.showinfo("Success", "API keys saved and validated successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save API keys: {str(e)}")


    def setup_gui(self):
        # Create main canvas with both vertical and horizontal scrollbars
        self.main_canvas = tk.Canvas(self.root)
        v_scrollbar = ttk.Scrollbar(self.root, orient="vertical", command=self.main_canvas.yview)
        h_scrollbar = ttk.Scrollbar(self.root, orient="horizontal", command=self.main_canvas.xview)
        
        self.scrollable_frame = ttk.Frame(self.main_canvas)
        
        # Configure canvas
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all"))
        )
        
        # Create window inside canvas with scrollable frame
        self.main_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        
        # Configure both scrollbars
        self.main_canvas.configure(
            yscrollcommand=v_scrollbar.set,
            xscrollcommand=h_scrollbar.set
        )
        
        # Pack scrollbars and canvas with proper fill and expand
        h_scrollbar.pack(side="bottom", fill="x")
        v_scrollbar.pack(side="right", fill="y")
        self.main_canvas.pack(side="left", fill="both", expand=True)
        
        # Add mousewheel scrolling for both directions
        self.main_canvas.bind_all("<MouseWheel>", self._on_mousewheel_y)  # Vertical scroll
        self.main_canvas.bind_all("<Shift-MouseWheel>", self._on_mousewheel_x)  # Horizontal scroll with Shift
        
        # Top frame for account info and control buttons
        top_frame = ttk.Frame(self.scrollable_frame, padding=10)
        top_frame.pack(fill=tk.X)

        # Left side - Account info
        account_frame = ttk.Frame(top_frame)
        account_frame.pack(side=tk.LEFT)

        ttk.Label(account_frame, text="Free USDT:").pack(side=tk.LEFT)
        ttk.Entry(account_frame, textvariable=self.free_usdt, width=15, state="readonly").pack(side=tk.LEFT, padx=5)

        ttk.Label(account_frame, text="USDT in Trade:").pack(side=tk.LEFT)
        ttk.Entry(account_frame, textvariable=self.usdt_in_trade, width=15, state="readonly").pack(side=tk.LEFT, padx=5)

        # Right side - Control buttons
        control_frame = ttk.Frame(top_frame)
        control_frame.pack(side=tk.RIGHT)

        self.start_button = ttk.Button(control_frame, text="Start", command=self.start_trading)
        self.start_button.pack(side=tk.LEFT, padx=5)

        self.stop_button = ttk.Button(control_frame, text="Stop", command=self.stop_trading, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)

        # Replace separate start/stop buying buttons with a single toggle button
        self.buying_button = ttk.Button(control_frame, text="Buy", command=self.toggle_buying, state=tk.DISABLED)
        self.buying_button.pack(side=tk.LEFT, padx=5)

        self.sell_button = ttk.Button(control_frame, text="Sell Selected", command=self.sell_selected_trade, state=tk.DISABLED)
        self.sell_button.pack(side=tk.LEFT, padx=5)

        # Add active trades dropdown
        self.active_trade_var = tk.StringVar()
        self.active_trade_dropdown = ttk.Combobox(control_frame, textvariable=self.active_trade_var, state="readonly", width=20)
        self.active_trade_dropdown.pack(side=tk.LEFT, padx=5)
        self.active_trade_dropdown.bind('<<ComboboxSelected>>', self.on_trade_selected)

        self.monitor_button = ttk.Button(control_frame, text="Show Monitor", command=self.show_monitoring_window)
        self.monitor_button.pack(side=tk.LEFT, padx=5)
        
        # Create a frame to hold both API and Email sections side by side
        config_container = ttk.Frame(self.scrollable_frame)
        config_container.pack(fill=tk.X, padx=10, pady=5)

        # API Configuration frame (left side)
        api_frame = ttk.LabelFrame(config_container, text="API Configuration", padding=2)
        api_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        # API Key
        ttk.Label(api_frame, text="API Key:").grid(row=0, column=0, padx=5, pady=2)
        self.api_key_var = tk.StringVar(value=self.api_key)
        self.api_key_entry = ttk.Entry(api_frame, textvariable=self.api_key_var, width=40)
        self.api_key_entry.grid(row=0, column=1, padx=5, pady=2)

        # API Secret
        ttk.Label(api_frame, text="API Secret:").grid(row=1, column=0, padx=5, pady=2)
        self.api_secret_var = tk.StringVar(value=self.api_secret)
        self.api_secret_entry = ttk.Entry(api_frame, textvariable=self.api_secret_var, width=40, show="*")
        self.api_secret_entry.grid(row=1, column=1, padx=5, pady=2)

        # Save API Button
        self.save_api_button = ttk.Button(api_frame, text="Save API Keys", command=self.save_api_keys)
        self.save_api_button.grid(row=2, column=0, columnspan=2, pady=5)

        # Email Configuration frame (right side)
        email_frame = ttk.LabelFrame(config_container, text="Email Notifications", padding=2)
        email_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        # Enable email notifications
        ttk.Checkbutton(email_frame, text="Enable Email Notifications", 
                            variable=self.email_enabled).grid(row=0, column=0, columnspan=2, padx=5)

        # Notification email
        ttk.Label(email_frame, text="Notification Email:").grid(row=1, column=0, padx=5, pady=2)
        ttk.Entry(email_frame, textvariable=self.notification_email, 
                  width=30).grid(row=1, column=1, padx=5, pady=2)

        # SMTP Settings
        ttk.Label(email_frame, text="SMTP Username:").grid(row=2, column=0, padx=5, pady=2)
        ttk.Entry(email_frame, textvariable=self.smtp_username, 
                  width=30).grid(row=2, column=1, padx=5, pady=2)

        ttk.Label(email_frame, text="SMTP Password:").grid(row=3, column=0, padx=5, pady=2)
        ttk.Entry(email_frame, textvariable=self.smtp_password, show="*",
                  width=30).grid(row=3, column=1, padx=5, pady=2)

        # Email Buttons frame
        email_buttons_frame = ttk.Frame(email_frame)
        email_buttons_frame.grid(row=4, column=0, columnspan=2, pady=5)

        # Test and Save buttons
        ttk.Button(email_buttons_frame, text="Test Email", 
                  command=self.test_email).pack(side=tk.LEFT, padx=5)
        ttk.Button(email_buttons_frame, text="Save Config", 
                  command=self.save_email_config).pack(side=tk.LEFT, padx=5)

        # Trading parameters frame
        param_frame = ttk.LabelFrame(self.scrollable_frame, text="Trading Parameters", padding=10)
        param_frame.pack(fill=tk.X, padx=10, pady=5)

        # Days to Analyze and X Factor
        ttk.Label(param_frame, text="Days to Analyze:").grid(row=0, column=0, padx=5, pady=5)
        ttk.Entry(param_frame, textvariable=self.days_to_analyze, width=10).grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(param_frame, text="X Factor:").grid(row=0, column=2, padx=5, pady=5)
        ttk.Entry(param_frame, textvariable=self.x_factor, width=10).grid(row=0, column=3, padx=5, pady=5)
        
        # Add Update Parameters button 
        ttk.Label(param_frame, text="Price Change%:").grid(row=0, column=4, padx=5, pady=5)
        ttk.Entry(param_frame, textvariable=self.price_change_threshold, width=10).grid(row=0, column=5, padx=5, pady=5)

       
        ttk.Label(param_frame, text="Last Candels:").grid(row=0, column=6, padx=5, pady=5)
        ttk.Entry(param_frame, textvariable=self.last_candels, width=10).grid(row=0, column=7, padx=5, pady=5)


        # Add Update Parameters button
        self.update_params_button = ttk.Button(param_frame, text="Force Update", command=self.update_trading_parameters)
        self.update_params_button.grid(row=0, column=8, padx=10, pady=5)

        # Create a container frame for Selling Plan and Coin Allocations sections
        parallel_frame = ttk.Frame(param_frame)
        parallel_frame.grid(row=1, column=0, columnspan=6, sticky='ew', pady=10)

        # Selling Plan section
        selling_plan_frame = ttk.LabelFrame(parallel_frame, text="Selling Plan", padding=5)
        selling_plan_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        ttk.Label(selling_plan_frame, text="Select Selling Plan:").grid(row=0, column=0, padx=5, pady=5)
        selling_plan_dropdown = ttk.Combobox(
            selling_plan_frame, textvariable=self.selling_plan,
            values=["Plan A", "Plan B", "Plan C"], state="readonly", width=15
        )
        selling_plan_dropdown.grid(row=0, column=1, padx=5, pady=5)

        # Plan A parameters
        ttk.Label(selling_plan_frame, text="Plan A - Sell Lower than Top %:").grid(row=1, column=0, padx=5, pady=5)
        ttk.Entry(selling_plan_frame, textvariable=self.sell_lower_top, width=10).grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(selling_plan_frame, text="Plan A - Sell Lower than Buy %:").grid(row=1, column=2, padx=5, pady=5)
        ttk.Entry(selling_plan_frame, textvariable=self.sell_lower_buy, width=10).grid(row=1, column=3, padx=5, pady=5)

        # Plan B parameters
        ttk.Label(selling_plan_frame, text="Plan B - Price Increase %:").grid(row=2, column=0, padx=5, pady=5)
        ttk.Entry(selling_plan_frame, textvariable=self.plan_b_price_increase, width=10).grid(row=2, column=1, padx=5, pady=5)

        ttk.Label(selling_plan_frame, text="Plan B - Stop Loss %:").grid(row=2, column=2, padx=5, pady=5)
        ttk.Entry(selling_plan_frame, textvariable=self.plan_b_stop_loss, width=10).grid(row=2, column=3, padx=5, pady=5)

            # In the Plan B parameters section
        ttk.Label(selling_plan_frame, text="Plan B - Time Limit (hours):").grid(row=2, column=4, padx=5, pady=5)
        ttk.Entry(selling_plan_frame, textvariable=self.plan_b_time_limit, width=10).grid(row=2, column=5, padx=5, pady=5)

        # Plan C parameters
        ttk.Label(selling_plan_frame, text="Plan C - Duration (hours):").grid(row=3, column=0, padx=5, pady=5)
        ttk.Entry(selling_plan_frame, textvariable=self.plan_c_duration, width=10).grid(row=3, column=1, padx=5, pady=5)

        ttk.Label(selling_plan_frame, text="Plan C - Initial Drop %:").grid(row=3, column=2, padx=5, pady=5)
        ttk.Entry(selling_plan_frame, textvariable=self.plan_c_initial_drop, width=10).grid(row=3, column=3, padx=5, pady=5)

        ttk.Label(selling_plan_frame, text="Plan C - Later Drop %:").grid(row=3, column=4, padx=5, pady=5)
        ttk.Entry(selling_plan_frame, textvariable=self.plan_c_later_drop, width=10).grid(row=3, column=5, padx=5, pady=5)

        # Coin Allocation section
        allocation_frame = ttk.LabelFrame(parallel_frame, text="Coin Allocations", padding=5)
        allocation_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        # Headers
        ttk.Label(allocation_frame, text="Slot").grid(row=0, column=0, padx=5)
        ttk.Label(allocation_frame, text="Coin Name").grid(row=0, column=1, padx=5)
        ttk.Label(allocation_frame, text="Current Price").grid(row=0, column=2, padx=5)
        ttk.Label(allocation_frame, text="Allocation %").grid(row=0, column=3, padx=5)
        ttk.Label(allocation_frame, text="USDT Value").grid(row=0, column=4, padx=5)

        # Add price labels
        self.price_labels = {
            f"coin{i}": ttk.Label(allocation_frame, text="0 USDT") for i in range(1, 5)
        }

        # Create rows for each coin
        for i in range(1, 5):
            ttk.Label(allocation_frame, text=f"Slot {i}").grid(row=i, column=0, padx=5, pady=2)
            ttk.Entry(allocation_frame, textvariable=self.coin_names[f"coin{i}"], width=15).grid(row=i, column=1, padx=5, pady=2)
            self.price_labels[f"coin{i}"].grid(row=i, column=2, padx=5, pady=2)
            ttk.Entry(allocation_frame, textvariable=self.coin_allocations[f"coin{i}"], width=10).grid(row=i, column=3, padx=5, pady=2)
            self.usdt_values[f"coin{i}"] = ttk.Label(allocation_frame, text="0.00 USDT")
            self.usdt_values[f"coin{i}"].grid(row=i, column=4, padx=5, pady=2)

        # Total row
        ttk.Label(allocation_frame, text="Total:").grid(row=5, column=0, columnspan=2, sticky='e', padx=5, pady=2)
        self.total_allocation_label = ttk.Label(allocation_frame, text="0%")
        self.total_allocation_label.grid(row=5, column=2, padx=5, pady=2)
        self.total_usdt_label = ttk.Label(allocation_frame, text="0 USDT")
        self.total_usdt_label.grid(row=5, column=3, padx=5, pady=2)

        # Add Set Allocation button
        self.allocate_button = ttk.Button(allocation_frame, text="Set Allocations", command=self.validate_and_set_allocation)
        self.allocate_button.grid(row=5, column=4, padx=5, pady=5)

        # Trade data frame
        trade_frame = ttk.LabelFrame(self.scrollable_frame, text="Top Coins by Volume", padding=10)
        trade_frame.pack(fill=tk.BOTH, expand=False, padx=10, pady=5)

        
        # Create trade table
        columns = ("Rank", "Coin Info", "Volume Info", "X Factor", "DIF > DEA")
        self.trade_table = ttk.Treeview(trade_frame, columns=columns, show='headings')

        # Configure columns
        self.trade_table.heading("Rank", text="Num")
        self.trade_table.heading("Coin Info", text="Name, 24h Volume")
        self.trade_table.heading("Volume Info", text="Days, Avg Volume")
        self.trade_table.heading("X Factor", text="X Factor")
        self.trade_table.heading("DIF > DEA", text="DIF > DEA")

        # Set column widths
        self.trade_table.column("Rank", width=50, anchor='center')
        self.trade_table.column("Coin Info", width=200)
        self.trade_table.column("Volume Info", width=200)
        self.trade_table.column("X Factor", width=100, anchor='center')
        self.trade_table.column("DIF > DEA", width=100, anchor='center')

        self.trade_table.pack(fill=tk.BOTH, expand=False)
        
        # Graph frame
        self.graph_frame = ttk.Frame(self.scrollable_frame)
        self.graph_frame.pack(fill=tk.BOTH, expand=False, padx=10, pady=5)
        self.setup_graph()
        
        
    def setup_graph(self):
        self.figure, self.ax = plt.subplots(figsize=(10, 4))
        self.canvas = FigureCanvasTkAgg(self.figure, self.graph_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        
    def toggle_buying(self):
        """Toggle buying operations on/off"""
        try:
            if not self.buying_enabled:
                # Start buying
                self.buying_enabled = True
                self.buying_button.configure(text="Buying Enabled")
                self.log_activity("\n=== Starting Buy Operations ===")
                x_factor_threshold = float(self.x_factor.get()) if self.x_factor.get() else 5.0

                # Check if allocations are set
                total_allocation = sum(float(v.get()) for v in self.coin_allocations.values())
                if total_allocation == 0:
                    messagebox.showwarning("Warning", "Please set coin allocations before starting buying!")
                    self.buying_enabled = False
                    self.buying_button.configure(text="Start Buying")
                    return

                # Check allocated coins and their x_factors
                coins_to_buy = []
                for i in range(1, 5):
                    coin_key = f"coin{i}"
                    coin_name = self.coin_names[coin_key].get()
                    allocation = float(self.coin_allocations[coin_key].get())
                    
                    if coin_name and allocation > 0:
                        symbol = coin_name + "USDT"
                        if symbol in self.coin_data:
                            x_factor = self.coin_data[symbol]['x_factor']
                            if x_factor > x_factor_threshold:
                                coins_to_buy.append({
                                    'symbol': symbol,
                                    'allocation': allocation,
                                    'x_factor': x_factor,
                                    'price': self.coin_data[symbol]['current_price']
                                })
                                self.log_activity(f"Adding {symbol} to buy list - X Factor: {x_factor:.2f}")

                # Execute buys for coins with x_factor > 5
                if coins_to_buy:
                    self.log_activity("\n=== Executing Buy Orders ===")
                    for coin in coins_to_buy:
                        if coin['symbol'] not in self.active_trades:
                            self.buy_coin(coin['symbol'], coin['price'])
                            self.log_activity(
                                f"Initiated buy for {coin['symbol']}:\n"
                                f"X Factor: {coin['x_factor']:.2f}\n"
                                f"Price: {coin['price']:.8f} USDT\n"
                                f"Allocation: {coin['allocation']}%"
                            )
                else:
                    self.log_activity("No coins found with X Factor > X FACTOR THRESHOLD in allocation section")
            
            else:
                # Stop buying
                self.buying_enabled = False
                self.buying_button.configure(text="Start Buying")
                self.log_activity("Buying operations disabled")

        except Exception as e:
            error_msg = f"Error toggling buy operations: {str(e)}"
            self.log_activity(error_msg)
            messagebox.showerror("Error", error_msg)
            self.buying_enabled = False
            self.buying_button.configure(text="Start Buying")
            
    def buy_coin(self, symbol, price):
        """Buy a coin with proper balance and quantity validation"""
        try:

                # Check if coin is already in active trades
            if symbol in self.active_trades:
                self.log_activity(f"Cannot buy {symbol}: Already in active trades")
                return
                
                # Find allocation key and check allocation
            allocation_key = None
            for i in range(1, 5):
                key = f"coin{i}"
                if self.coin_names[key].get() + "USDT" == symbol:
                    allocation_key = key
                    break
            
            if not allocation_key:
                self.log_activity(f"Cannot buy {symbol}: Not found in allocation section")
                return

                    # Check if allocation is 0
            allocation_percent = float(self.coin_allocations[allocation_key].get())
            if allocation_percent <= 0:
                self.log_activity(f"Cannot buy {symbol}: Allocation is 0%")
                return
            
                # Check if coin was bought today
            today = datetime.now().date()
            trade_history_today = [
                trade for trade in self.trade_history 
                if trade['symbol'] == symbol and trade['timestamp'].date() == today
            ]
            if trade_history_today:
                self.log_activity(f"Cannot buy {symbol}: Already traded today")
                return
            
            # Get fresh price first
            try:
                ticker = self.client.get_ticker(symbol=symbol)
                fresh_price = float(ticker['lastPrice'])
                self.log_activity(f"Fresh price for {symbol}: {fresh_price:.8f} USDT")
                price = fresh_price  # Use fresh price
            except Exception as e:
                self.log_activity(f"Error getting fresh price for {symbol}: {str(e)}")
                return

            # Get real-time account balance
            try:
                account = self.client.get_account()
                usdt_balance = float(next(
                    asset['free'] for asset in account['balances'] 
                    if asset['asset'] == 'USDT'
                ))
                self.available_usdt = usdt_balance
                self.free_usdt.set(str(usdt_balance))
                
                self.log_activity(f"Current USDT balance: {usdt_balance:.2f}")
                
                if usdt_balance <= 0:
                    self.log_activity(f"Cannot buy {symbol}: Insufficient USDT balance")
                    return
            except Exception as e:
                self.log_activity(f"Error getting account balance: {str(e)}")
                return

            # Get symbol info for precision and filters
            info = self.client.get_symbol_info(symbol)
            if not info:
                self.log_activity(f"Cannot buy {symbol}: Symbol info not found")
                return
            
            # #Get LOT_SIZE AND MARKET_LOT_SIZE filter
            # lot_size_filter = next(f for f in info['filters'] if f['filterType'] == 'LOT_SIZE')
            # market_lot_size_filter =next(f for f in info['filters']if f['filterType']== 'MARKET_LOT_SIZE')
            
            # min_qty = max (float(lot_size_filter['minQty']), float(market_lot_size_filter['minQty']))
            # max_qty = min (float(lot_size_filter['maxQty']), float(market_lot_size_filter['maxQyt']))
            # step_size = float(lot_size_filter['stepSize'])

            # #calculate quantity bassed on investment
            # qunatity = investment / price
             
            # #Adjust quantity to meet lot size requirements
            # quantity = math.floor(quantity / step_size) *step_size
            # quantity = float('{:.8f}'.format(quantity))

            # if quantity < min_qty:
            #     self.log_activity(
            #         f"\nCannot buy {symbol}: Quantity too small\n"
            #         f"Calculated: {quantity}\n"
            #         f"Minimum: {min_qty}\n"
            #     )
            #     return
            
            # if quantity>max_qty:
            #     quantity = math.floor(max_qty / step_size) * step_size
            
            # self.log_activity(
            #     f"\nOrder quantity validation for {symbol}:\n"
            #     f"Min Qty: {min_qty}\n"
            #     f"Max Qty: {max_qty}\n"
            #     f"Step Size: {step_size}\n"
            #     f"Final Quantity: {quantity:.8f}\n"
            # )

            # Get minimum notional value
            min_notional = None
            for f in info['filters']:
                if f['filterType'] in ['MIN_NOTIONAL', 'NOTIONAL']:
                    min_notional = float(f['minNotional'])
                    break

            if not min_notional:
                min_notional = 11  # Default safe value
                self.log_activity(f"Using default minimum notional value: {min_notional} USDT")


            # Find allocation key
            allocation_key = None
            for i in range(1, 5):
                key = f"coin{i}"
                if self.coin_names[key].get() + "USDT" == symbol:
                    allocation_key = key
                    break

            if not allocation_key:
                self.log_activity(f"Cannot buy {symbol}: Not found in allocation section")
                return
                # Calculate investment amount
            allocation_percent = float(self.coin_allocations[allocation_key].get())
            investment = self.calculate_investment_amount(usdt_balance, allocation_percent, min_notional)
            
            if investment is None:
                self.log_activity(
                    f"\nCannot buy {symbol}: Investment calculation failed\n"
                    f"Available balance: {usdt_balance:.2f} USDT\n"
                    f"Requested allocation: {allocation_percent:.2f}%\n"
                    f"Minimum required: {min_notional:.2f} USDT"
                )
                return
        
                # Check if investment meets minimum notional
            if investment < min_notional:
                self.log_activity(
                    f"\nCannot buy {symbol}: Investment too small\n"
                    f"Your investment: {investment:.2f} USDT\n"
                    f"Minimum required: {min_notional:.2f} USDT\n"
                    f"Available balance: {usdt_balance:.2f} USDT"
                )
                return

                            # Get lot size filter for quantity precision
            lot_size_filter = next(f for f in info['filters'] if f['filterType'] == 'LOT_SIZE')
            step_size = float(lot_size_filter['stepSize'])
            precision = len(str(step_size).split('.')[-1].rstrip('0'))


                # Calculate quantity with proper rounding
            quantity = investment / price
            quantity = math.floor(quantity / float(step_size)) * float(step_size)
            quantity = round(quantity, precision)


            # Verify final notional value
            final_cost = quantity * price
            if final_cost > usdt_balance:
                self.log_activity(
                    f"\nCannot buy {symbol}: Final cost exceeds balance\n"
                    f"Final cost: {final_cost:.2f} USDT\n"
                    f"Available balance: {usdt_balance:.2f} USDT"
                )
                return
            
            # Log order details
            self.log_activity(
                f"\nPreparing buy order for {symbol}:\n"
                f"Available Balance: {usdt_balance:.2f} USDT\n"
                f"Investment Amount: {investment:.2f} USDT\n"
                f"Final Cost: {final_cost:.2f} USDT\n"
                f"Price: {price:.8f} USDT\n"
                f"Quantity: {quantity:.8f}"
            )

            
            # Execute buy order if meets minimum notional
            if final_cost >= min_notional and final_cost <= usdt_balance:
                order = self.client.create_order(
                    symbol=symbol,
                    side='BUY',
                    type='MARKET',
                    quantity=quantity
                )
                

            # Process successful order
            filled_quantity = float(order['executedQty'])
            filled_price = float(order['cummulativeQuoteQty']) / filled_quantity
            total_cost = filled_price * filled_quantity  # Calculate actual cost

            # Update USDT balances
            current_free_usdt = float(self.free_usdt.get())
            current_usdt_in_trade = float(self.usdt_in_trade.get())
            
            # Subtract from free USDT and add to USDT in trade
            self.free_usdt.set(f"{current_free_usdt - total_cost:.2f}")
            self.usdt_in_trade.set(f"{current_usdt_in_trade + total_cost:.2f}")

            # Record trade
            self.active_trades[symbol] = {
                'buy_price': filled_price,
                'quantity': filled_quantity,
                'allocation': allocation_percent,
                'entry_time': datetime.now(),
                'order_id': order['orderId'],
                'highest_price': filled_price,
                'cost_in_usdt': total_cost 
            }

            self.save_active_trades_to_file()
            
            # Update USDT in trade value
            self.update_usdt_in_trade()  # Add this line
                        
            # Update UI
            self.update_monitoring()
            self.update_active_trade_dropdown()
            self.log_activity(
                f"\nBuy order executed successfully for {symbol}:\n"
                f"Filled Price: {filled_price:.8f} USDT\n"
                f"Filled Quantity: {filled_quantity:.8f}\n"
                f"Total Cost: {(filled_price * filled_quantity):.2f} USDT"
                f"Free USDT Remaining: {self.free_usdt.get()} USDT\n"
                f"USDT in Trades: {self.usdt_in_trade.get()} USDT"
            )

        except Exception as e:
            error_msg = f"Error buying {symbol}: {str(e)}"
            self.log_activity(error_msg)
            messagebox.showerror("Error", error_msg)

    def start_trading(self):
        """Start trading with improved responsiveness and feedback"""
        try:
            self.log_activity("\n=== Starting Trading Bot ===")
            self.running = True
            
            # Disable start button and enable stop button immediately
            self.start_button.configure(state=tk.DISABLED)
            self.stop_button.configure(state=tk.NORMAL)
            self.buying_button.configure(state=tk.NORMAL)
            
            # Update UI to show loading state
            self.log_activity("Initializing... please wait")
            self.root.update()  # Force UI update
            
            # Initialize start time
            self.start_time = datetime.now()
            
            # Start continuous trade updates
            self.update_trades()  # Start the 1-second update cycle
        
            # Load Binance data in a separate thread
            def load_data():
                try:
                    # First check API connection
                    self.client.ping()
                    self.log_activity("Connected to Binance API")
                    
                    # Update account balance
                    balance = self.update_account_balance()
                    self.log_activity(f"Account balance: {balance:.2f} USDT")
                    
                    
                    # Load and validate active trades from file
                    self.load_active_trades_from_file()


                    # # Load active trades from Binance
                    # self.log_activity("Loading active trades from Binance...")
                    # self.load_binance_trades()
                    
                    # Start price updates
                    if not self.price_update_after_id:
                        self.start_price_updates()
                    
                    # Start graph updates
                    if not self.graph_update_after_id:
                        self.update_graph_timer()
                    
                    # Start data thread
                    self.start_data_thread()
                    
                    self.log_activity("Bot started successfully!")
                    
                except Exception as e:
                    self.log_activity(f"Error during startup: {str(e)}")
                    self.root.after(0, lambda: self.stop_trading())  # Stop trading on main thread
            
            # Create and start loading thread
            loading_thread = threading.Thread(target=load_data)
            loading_thread.daemon = True
            loading_thread.start()
            
        except Exception as e:
            error_msg = f"Error starting trading: {str(e)}"
            self.log_activity(error_msg)
            messagebox.showerror("Error", error_msg)
            self.stop_trading()

    def stop_trading(self):
        try:
            self.running = False
            self.buying_enabled = False
            self.start_button.configure(state=tk.NORMAL)
            self.stop_button.configure(state=tk.DISABLED)
            self.buying_button.configure(state=tk.NORMAL)  # Disable the buying toggle button
            self.buying_button.configure(text="Buy")  # Reset button text
        
            # Save trade history before stopping
            if self.active_trades:
                self.save_trade_data()
            else:
                self.log_activity("No active trades to save")
        except Exception as e:
            self.log_activity(f"Error stopping trading: {str(e)}")

    def on_closing(self):
        """Handle bot closing event with options"""
        try:
                # First check if there's any data or active processes
            has_active_data = (
                hasattr(self, 'active_trades') and bool(self.active_trades) or
                hasattr(self, 'coin_data') and bool(self.coin_data)
            )

            if not has_active_data:
                # No data to save, just cleanup and close
                try:
                    # Cancel any pending after callbacks safely
                    if hasattr(self, 'price_update_after_id') and self.price_update_after_id:
                        self.root.after_cancel(self.price_update_after_id)
                    if hasattr(self, 'graph_update_after_id') and self.graph_update_after_id:
                        self.root.after_cancel(self.graph_update_after_id)
                    
                    # Stop all updates
                    self.running = False
                    self.buying_enabled = False
                    
                    # Destroy root
                    self.root.quit()
                    self.root.destroy()
                    return
                except Exception as e:
                    print(f"Error during simple close: {str(e)}")
                    os._exit(0)  # Force exit if normal close fails
                    return

            # If we have active data, handle proper shutdown
            response = messagebox.askyesnocancel(
                "Exit",
                "Do you want to save current data before exiting?"
            )
            
            if response is None:  # Cancel
                return
                
            if response:  # Yes, save data
                try:
                    # Cancel any pending after callbacks
                    if hasattr(self, 'price_update_after_id') and self.price_update_after_id:
                        self.root.after_cancel(self.price_update_after_id)
                    if hasattr(self, 'graph_update_after_id') and self.graph_update_after_id:
                        self.root.after_cancel(self.graph_update_after_id)
                    
                    # Stop all updates
                    self.running = False
                    self.buying_enabled = False

                    # Save active trades if any
                    if self.active_trades:
                        serializable_trades = {}
                        for symbol, trade in self.active_trades.items():
                            trade_copy = trade.copy()
                            if 'entry_time' in trade_copy:
                                trade_copy['entry_time'] = trade_copy['entry_time'].strftime('%Y-%m-%d %H:%M:%S')
                            serializable_trades[symbol] = trade_copy

                        with open('active_trades.json', 'w') as f:
                            json.dump(serializable_trades, f)
                        self.log_activity("Active trades saved successfully")

                except Exception as e:
                    self.log_activity(f"Error saving data during shutdown: {str(e)}")
                    
            else:  # No, don't save
                try:
                    # Clear any saved data
                    if os.path.exists('active_trades.json'):
                        with open('active_trades.json', 'w') as f:
                            json.dump({}, f)
                except Exception as e:
                    self.log_activity(f"Error clearing data: {str(e)}")

            # Final cleanup and exit
            try:
                self.root.quit()
                self.root.destroy()
            except Exception as e:
                print(f"Error during final cleanup: {str(e)}")
                os._exit(0)  # Force exit if normal shutdown fails

        except Exception as e:
            print(f"Critical error during shutdown: {str(e)}")
            os._exit(0)  # Force exit in case of critical failure
        
    # def load_binance_trades(self):
    #     """Load all active trades and trade history directly from Binance"""
    #     try:
    #         self.log_activity("\n=== Loading Trades from Binance ===")
            
    #         # Clear existing data
    #         self.active_trades.clear()
    #         self.trade_history.clear()
            
    #         # Get account information
    #         account = self.client.get_account()
    #         # Filter out zero/low balances and USDT
    #         non_zero_balances = {}
            
    #         # Get current prices first
    #         tickers = self.client.get_ticker()
    #         ticker_prices = {t['symbol']: float(t['lastPrice']) for t in tickers}
            
    #         # Filter balances considering both quantity and USDT value
    #         for asset in account['balances']:
    #             if asset['asset'] != 'USDT':
    #                 quantity = float(asset['free'])
    #                 symbol = f"{asset['asset']}USDT"
                    
    #                 if symbol in ticker_prices:
    #                     current_price = ticker_prices[symbol]
    #                     usdt_value = quantity * current_price
                        
    #                     # Only include if quantity > 0 and USDT value >= 1
    #                     if quantity > 0.00000001 and usdt_value >= 1:
    #                         non_zero_balances[asset['asset']] = quantity
    #                     # else:
    #                         # self.log_activity(
    #                         #     f"Skipping {symbol}: "
    #                         #     f"Quantity: {quantity:.8f}, "
    #                         #     f"USDT Value: {usdt_value:.2f}"
    #                         # )
            
    #         if not non_zero_balances:
    #             self.log_activity("No valid balances found")
    #             return
            
    #         # Load active trades
    #         for asset, balance in non_zero_balances.items():
    #             symbol = f"{asset}USDT"
    #             if symbol not in ticker_prices:
    #                 continue
                    
    #             try:
    #                 # Get trade history for this symbol
    #                 trades = self.client.get_my_trades(symbol=symbol)
    #                 if not trades:
    #                     continue
                        
    #                 # Find the most recent BUY trade
    #                 buy_trades = [t for t in trades if t['isBuyer']]
    #                 if not buy_trades:
    #                     continue
                        
    #                 latest_buy = max(buy_trades, key=lambda x: x['time'])
                    
    #                 # Calculate entry time
    #                 entry_time = datetime.fromtimestamp(latest_buy['time']/1000)
                    
    #                 # Get current price and values
    #                 current_price = ticker_prices[symbol]
    #                 buy_price = float(latest_buy['price'])
    #                 highest_price = max(current_price, buy_price)
                    
    #                 # Calculate USDT value
    #                 usdt_value = balance * current_price
                    
    #                 # Only add trade if USDT value >= 1
    #                 if usdt_value >= 1:
    #                     # Store active trade data
    #                     self.active_trades[symbol] = {
    #                         'buy_price': buy_price,
    #                         'quantity': balance,
    #                         'entry_time': entry_time,
    #                         'current_price': current_price,
    #                         'highest_price': highest_price,
    #                         'order_id': latest_buy['orderId'],
    #                         'cost_in_usdt': usdt_value,
    #                         'allocation': 0  # Will be calculated later
    #                     }
                        
    #                     self.log_activity(
    #                         f"\nFound active trade for {symbol}:\n"
    #                         f"Buy Price: {buy_price:.8f}\n"
    #                         f"Current Price: {current_price:.8f}\n"
    #                         f"Quantity: {balance:.8f}\n"
    #                         f"USDT Value: {usdt_value:.2f}"
    #                     )
    #                 else:
    #                     self.log_activity(
    #                         f"Skipping {symbol} due to low USDT value: {usdt_value:.2f}"
    #                     )
                        
    #             except Exception as e:
    #                 self.log_activity(f"Error processing active trade for {symbol}: {str(e)}")
    #                 continue
                        
    #         self.log_activity(f"\nLoaded {len(self.active_trades)} valid active trades")
                        
    #     except Exception as e:
    #         self.log_activity(f"Error loading trades from Binance: {str(e)}")
    #         return {}
    


    def clear_active_trades_data(self):
        """Clear active trades data and coin allocations"""
        try:
            # Clear active trades data
            self.active_trades.clear()
            
            # Clear coin allocations data
            allocation_data = {
                'coin_names': {k: '' for k in self.coin_names.keys()},
                'coin_allocations': {k: '0' for k in self.coin_allocations.keys()}
            }
            
            # Save empty data to files
            with open('active_trades.json', 'w') as f:
                json.dump({}, f)
                
            with open('coin_allocations.json', 'w') as f:
                json.dump(allocation_data, f)
            
            # Update GUI to reflect cleared data
            for i in range(1, 5):
                coin_key = f"coin{i}"
                self.coin_names[coin_key].set("")
                self.coin_allocations[coin_key]
                self.price_labels[coin_key].config(text="0.00000000 USDT")
                self.usdt_values[coin_key].config(text="0.00 USDT")
            
            # Update total labels
            self.total_allocation_label.config(text="0%")
            self.total_usdt_label.config(text="0 USDT")
            
            self.log_activity("Active trades and coin allocations data cleared")
            
        except Exception as e:
            self.log_activity(f"Error clearing data: {str(e)}")
            messagebox.showerror("Error", f"Failed to clear data: {str(e)}")

    def update_usdt_in_trade(self):
        """Update USDT in trade value based on current active trades"""
        try:
            total_usdt_in_trade = 0
            
            # Calculate total USDT value of all active trades
            for symbol, trade in self.active_trades.items():
                if trade.get('current_price') and trade.get('quantity'):
                    current_value = trade['current_price'] * trade['quantity']
                    total_usdt_in_trade += current_value
            
            # Update the display
            self.usdt_in_trade.set(f"{total_usdt_in_trade:.2f}")
            
        except Exception as e:
            self.log_activity(f"Error updating USDT in trade: {str(e)}")

    def start_data_thread(self):
        self.data_thread = threading.Thread(target=self.update_data_loop)
        self.data_thread.daemon = True
        self.data_thread.start()
        
    def update_data_loop(self):
        """Main data update loop with optimized fetching"""
        while self.running:
            try:
                # Check internet connectivity
                if not self.check_internet_connectivity():
                    self.handle_connectivity_issue()
                    continue
                
                # Calculate total allocation of active trades
                total_allocation = self.calculate_active_trades_allocation()
                
                # Only fetch data for 50 coins if:
                # 1. There are fewer than 4 active trades OR
                # 2. Total allocation is less than 100%
                if len(self.active_trades) <= 4 and total_allocation < 100:
                    
                    self.log_activity("Fetching data for 1500 coins...")
                    self.update_coin_data()  # Fetch data for 1500 coins
                    self.update_trade_table()
                else:
                    self.log_activity("Skipping 1500 coins data fetch - maximum trades reached and fully allocated")
                
                # Update active trades data
                self.update_active_trades_data()
                
                # Update other UI elements
                self.update_trades()
                self.update_graph()
                self.update_monitoring()
                
                # Wait for 10 seconds before next update
                for _ in range(1):  # Changed to 1 since we want 10-second intervals
                    if not self.running:
                        break
                    time.sleep(30)
                    
            except Exception as e:
                self.log_activity(f"Error in data loop: {str(e)}")
                self.stop_trading()

    def calculate_active_trades_allocation(self):
        """Calculate total allocation of active trades"""
        try:
            total_allocation = 0
            for trade in self.active_trades.values():
                total_allocation += trade.get('allocation', 0)
            return total_allocation
        except Exception as e:
            self.log_activity(f"Error calculating active trades allocation: {str(e)}")
            self.log_activity(f"Error in data loop: {str(e)}")
            if "Network" in str(e) or "Connection" in str(e):
                self.handle_connectivity_issue()
            else:
                time.sleep(5)  # Wait before retrying on other errors

    def update_active_trades_data(self):
        """Update data only for active trades"""
        try:
            # Get all tickers at once
            tickers = self.client.get_ticker()
            
            # Create a dictionary for faster lookup
            ticker_dict = {t['symbol']: t for t in tickers}
            
            for symbol in list(self.active_trades.keys()):  # Create a copy of keys to avoid modification during iteration
                try:
                    # Check if symbol exists in tickers
                    if symbol not in ticker_dict:
                        self.log_activity(f"Warning: Could not find {symbol} in current tickers")
                        continue
                        
                    ticker = ticker_dict[symbol]
                    current_price = float(ticker['lastPrice'])
                    
                    # Update coin_data if it exists
                    if symbol not in self.coin_data:
                        self.coin_data[symbol] = {}
                    # self.coin_data[symbol]['current_price'] = current_price
                    
                    # Update active trade data
                    self.active_trades[symbol]['current_price'] = current_price
                    
                    # Update monitoring window's current trades section if it exists
                    if hasattr(self, 'monitor_table') and self.monitor_table and \
                       self.monitoring_window and self.monitoring_window.winfo_exists():
                        # Remove existing entry for this symbol
                        for item in self.monitor_table.get_children():
                            if self.monitor_table.item(item)['values'][0] == symbol:
                                self.monitor_table.delete(item)
                        
                        # Get trade data
                        trade = self.active_trades[symbol]
                        profit = (current_price - trade['buy_price']) * trade['quantity']
                        duration = datetime.now() - trade.get('entry_time', datetime.now())
                        
                        # Format duration
                        hours = duration.seconds // 3600
                        minutes = (duration.seconds % 3600) // 60
                        duration_str = f"{hours}h {minutes}m"
                        
                        # Add updated entry
                        self.monitor_table.insert('', 'end', values=(
                            symbol,
                            f"{trade['buy_price']:.8f}",
                            f"{current_price:.8f}",
                            f"{profit:.2f}",
                            duration_str
                        ))
                    
                        self.log_activity(f"Updated {symbol} price: {current_price:.8f} USDT")
                    if trade == None:
                        self.usdt_in_trade.set(f"{self.usdt_in_trade.get()} USDT")
                except Exception as e:
                    self.log_activity(f"Error updating data for {symbol}: {str(e)}")
                    continue
            if self.running == True:
                # Schedule next update in 1 second if monitoring window exists
                if hasattr(self, 'monitoring_window') and self.monitoring_window and self.monitoring_window.winfo_exists():
                    self.monitoring_window.after(5000, self.update_active_trades_data)
            
        except Exception as e:
            self.log_activity(f"Error in update_active_trades_data: {str(e)}")
            # Try to reschedule even if there was an error
            if hasattr(self, 'monitoring_window') and self.monitoring_window and self.monitoring_window.winfo_exists():
                self.monitoring_window.after(5000, self.update_active_trades_data)

    def update_top_coins_data(self):
        """Update data only for tracked and top coins"""
        try:
            tickers = self.client.get_ticker()
            current_tracked_coins = set(self.active_trades.keys())
            top_coins = set(coin for coin, _ in self.get_top_five_candidates())
            x_factor_threshold = float(self.x_factor.get()) + 1.0
            selected_interval = self.interval_options[self.volume_interval.get()]
            
            # Get current time
            end_time = datetime.now()
            start_time = end_time - timedelta(days=int(self.days_to_analyze.get()) + 26 + 9)
            
            # Update existing top coins first
            for symbol in top_coins:
                ticker = next((t for t in tickers if t['symbol'] == symbol), None)
                if ticker:
                    self._update_coin_data(symbol, ticker, selected_interval, start_time, end_time)
            
            # Check other coins for conditions
            potential_coins = []
            for ticker in tickers:
                symbol = ticker['symbol']
                if (symbol.endswith('USDT') and 
                    symbol not in top_coins and 
                    symbol not in current_tracked_coins):
                    
                    try:
                        # Get basic volume data first
                        selected_interval = Client.KLINE_INTERVAL_5MINUTE
                        klines = self.client.get_historical_klines(
                            symbol,
                            selected_interval,
                            start_str=(datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
                        )
                        
                        if klines:
                            # Use the volume from the most recent candlestick
                            volume_24h = float(klines[-1][7])  # Candlestick volume
                            # volume_24h *= current_price  # Multiply with current price
                            self.log_activity(f"Fetched 24h candlestick volume for {symbol}: {volume_24h:.2f} USDT  {float(klines[-1][5])}")
                        else:
                            self.log_activity(f"No candlestick data found for {symbol}")
                            continue
                        if volume_24h == 0:
                            continue
                            
                        # Get historical data
                        klines = self.client.get_historical_klines(
                            symbol,
                            selected_interval,
                            start_str=start_time.strftime('%Y-%m-%d'),
                            end_str=end_time.strftime('%Y-%m-%d')
                        )
                        
                        if klines:
                            volumes = [float(k[7]) for k in klines]
                            close_prices = [float(k[7]) for k in klines]
                            avg_volume = sum(volumes) / len(volumes)
                            x_factor = volume_24h / avg_volume if avg_volume > 0 else 0
                            macd, signal = self.calculate_macd(close_prices)
                            
                            # Check if coin meets criteria
                            if (x_factor_threshold > x_factor and macd > signal):
                                current_price = float(ticker['lastPrice'])
                                self.coin_data[symbol] = {
                                    '24h_volume': volume_24h,
                                    'avg_volume': avg_volume,
                                    'current_price': current_price,
                                    'x_factor': x_factor,
                                    'macd': macd,
                                    'signal': signal
                                }
                                potential_coins.append((symbol, x_factor))
                                
                    except Exception as e:
                        continue
            
            # Log new potential candidates
            if potential_coins:
                self.log_activity("\n=== New Coins Meeting Criteria ===")
                for symbol, x_factor in sorted(potential_coins, key=lambda x: x[1], reverse=True):
                    self.log_activity(
                        f"{symbol}: X Factor: {x_factor:.2f}, "
                        f"DIF > DEA: Yes"
                    )
            
            # Update the trade table to reflect changes
            self.update_trade_table()
                    
        except Exception as e:
            self.log_activity(f"Error updating top coins: {str(e)}")

    def _update_coin_data(self, symbol, ticker, interval, start_time, end_time):
        """Helper method to update individual coin data"""
        try:
            current_price = float(ticker['lastPrice'])

            # Fetch candlestick data for 24h volume
            klines = self.client.get_historical_klines(
                symbol,
                Client.KLINE_INTERVAL_5MINUTE,
                start_str=(datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
            )

            if klines:
                # Use the volume from the most recent candlestick
                volume_24h = float(klines[-1][7])  # Quote asset volume (8th element)
            else:
                self.log_activity(f"No candlestick data found for {symbol}")
                return False

            # Fetch historical data for the selected interval
            klines = self.client.get_historical_klines(
                symbol,
                interval,
                start_str=start_time.strftime('%Y-%m-%d'),
                end_str=end_time.strftime('%Y-%m-%d')
            )

            if klines:
                # Convert klines to DataFrame
                columns = [
                    'Open Time', 'Open', 'High', 'Low', 'Close', 'Volume', 'Close Time',
                    'Quote Asset Volume', 'Number of Trades', 'Taker Buy Base Asset Volume',
                    'Taker Buy Quote Asset Volume', 'Ignore'
                ]
                df = pd.DataFrame(klines, columns=columns)
                df['Quote Asset Volume'] = pd.to_numeric(df['Quote Asset Volume'])

                # Calculate avg_volume using Quote Asset Volume
                avg_volume = df['Quote Asset Volume'].mean()
                x_factor = volume_24h / avg_volume if avg_volume > 0 else 0

                # Calculate MACD
                close_prices = pd.to_numeric(df['Close'])
                macd, signal = self.calculate_macd(close_prices)

                # Store data in coin_data dictionary
                self.coin_data[symbol] = {
                    '24h_volume': volume_24h,
                    'avg_volume': avg_volume,
                    'current_price': current_price,
                    'x_factor': x_factor,
                    'macd': macd,
                    'signal': signal
                }
                return True
            else:
                self.log_activity(f"No historical data found for {symbol}")
                return False

        except Exception as e:
            self.log_activity(f"Error updating {symbol}: {str(e)}")
            return False

    def get_top_five_candidates(self):
        """Get top 5 coins meeting criteria"""
        try:
            x_factor_threshold = float(self.x_factor.get()) + 1.0
            candidates = sorted(
                [(k, v) for k, v in self.coin_data.items() 
                 if k.endswith('USDT') 
                 and x_factor_threshold > v['x_factor'] 
                 and v['macd'] > v['signal']],
                key=lambda x: x[1]['x_factor'],
                reverse=True
            )[:5]
            return candidates
        except Exception as e:
            self.log_activity(f"Error getting top candidates: {str(e)}")
            return []

    def update_trade_table(self):
        """Update the top coins table and refresh allocations"""
        try:
            # Clear existing items
            for item in self.trade_table.get_children():
                self.trade_table.delete(item)

            # Configure columns if needed
            if not hasattr(self, 'columns_configured'):
                # Define all columns first
                self.trade_table["columns"] = ("Rank", "Coin Info", "Volume Info", "X Factor", "Prev X", "Price Change", "DIF > DEA")
                
                # Set column headings
                self.trade_table.heading("Rank", text="Num")
                self.trade_table.heading("Coin Info", text="Name, 24h Volume")
                self.trade_table.heading("Volume Info", text="Days, Avg Volume")
                self.trade_table.heading("X Factor", text="X Factor")
                self.trade_table.heading("Prev X", text="Previous X")
                self.trade_table.heading("Price Change", text="24h Change%")
                self.trade_table.heading("DIF > DEA", text="DIF > DEA")
                
                # Set column widths
                self.trade_table.column("Rank", width=50, anchor='center',minwidth=30, stretch=False)
                self.trade_table.column("Coin Info", width=200, minwidth=100, stretch=False)
                self.trade_table.column("Volume Info", width=200,minwidth=100, stretch=False)
                self.trade_table.column("X Factor", width=100, anchor='center', minwidth=50, stretch=False)
                self.trade_table.column("Prev X", width=100, anchor='center', minwidth=50, stretch=False)
                self.trade_table.column("Price Change", width=100, anchor='center', minwidth=50, stretch=False)
                self.trade_table.column("DIF > DEA", width=100, anchor='center', minwidth=50, stretch=False)
                
                self.columns_configured = True

            if not self.coin_data:
                self.log_activity("No coin data available")
                return

            # Filter and sort coins
            x_factor_threshold = float(self.x_factor.get()) + 1.0
            all_filtered_coins = []
            
            for symbol, data in self.coin_data.items():
                try:
                    if (symbol.endswith('USDT') and 
                        x_factor_threshold > data['x_factor'] and 
                        data['macd'] > data['signal']):
                        all_filtered_coins.append((symbol, data))
                except KeyError:
                    continue
            
            # Sort by x_factor
            all_filtered_coins.sort(key=lambda x: x[1]['x_factor'], reverse=True)
            top_coins = all_filtered_coins[:5]

            # Update allocation section with top coins
            for i in range(1, 5):
                coin_key = f"coin{i}"
                if i <= len(top_coins):
                    symbol, data = top_coins[i-1]
                    coin_name = symbol.replace('USDT', '')
                    
                    # Set coin name
                    self.coin_names[coin_key].set(coin_name)
                    
                    # Set current price
                    current_price = data['current_price']
                    self.price_labels[coin_key].config(text=f"{current_price:.8f} USDT")
                    
                    # Set default allocation if not set
                    if float(self.coin_allocations[coin_key].get() or 0) == 0:
                        self.coin_allocations[coin_key]

                    # Calculate and update USDT value
                    allocation_percent = float(self.coin_allocations[coin_key].get())
                    total_balance = float(self.free_usdt.get())
                    usdt_value = total_balance * (allocation_percent / 100)
                    self.usdt_values[coin_key].config(text=f"{usdt_value:.2f} USDT")
                else:
                    # Clear unused slots
                    self.coin_names[coin_key].set("")
                    self.coin_allocations[coin_key]
                    self.price_labels[coin_key].config(text="0.00000000 USDT")
                    self.usdt_values[coin_key].config(text="0.00 USDT")

            # Update trade table display
            current_position = 1
            for symbol, data in top_coins:
                try:
                    # Get 24h price change percentage from Binance
                    ticker = next((t for t in self.client.get_ticker() if t['symbol'] == symbol), None)
                    price_change = float(ticker['priceChangePercent']) if ticker else 0
                    
                    volume_24h = self.format_volume(data['24h_volume'])
                    avg_volume = self.format_volume(data['avg_volume'])
                    current_x = data['x_factor']
                    prev_x = self.previous_x_factors.get(symbol, "N/A")
                    dif_signal = "Yes" if data['macd'] > data['signal'] else "No"
                    
                    # Add [ACTIVE] tag if coin is in active trades
                    coin_info = f"{symbol} ({volume_24h})"
                    if symbol in self.active_trades:
                        coin_info += " [ACTIVE]"
                    
                    # Insert with price change percentage
                    item_id = self.trade_table.insert('', 'end', values=(
                        f"{current_position}",
                        coin_info,
                        f"{self.days_to_analyze.get()}, {avg_volume}",
                        f"{current_x:.2f}x",
                        f"{prev_x if isinstance(prev_x, str) else f'{prev_x:.2f}x'}",
                        f"{price_change:+.2f}%",  # Add + sign for positive values
                        dif_signal
                    ))
                    
                    # Color code the price change
                    if price_change > 0:
                        self.trade_table.tag_configure(f'green_{current_position}', foreground='green')
                        self.trade_table.item(item_id, tags=(f'green_{current_position}',))
                    elif price_change < 0:
                        self.trade_table.tag_configure(f'red_{current_position}', foreground='red')
                        self.trade_table.item(item_id, tags=(f'red_{current_position}',))
                    
                    # Store current x_factor for next comparison
                    self.previous_x_factors[symbol] = current_x
                    current_position += 1
                    
                except Exception as e:
                    self.log_activity(f"Error adding {symbol} to table: {str(e)}")
                    continue
                    
            self.log_activity(f"Updated trade table with {current_position-1} coins")
            
            # Calculate and update total allocation
            total_allocation = sum(float(v.get()) for v in self.coin_allocations.values())
            self.total_allocation_label.config(text=f"{total_allocation:.2f}%")
            
            # Update total USDT value
            total_balance = float(self.free_usdt.get())
            allocated_usdt = total_balance * (total_allocation / 100)
            self.total_usdt_label.config(text=f"{allocated_usdt:.2f} / {total_balance:.2f} USDT")

            self.log_activity(f"Updated trade table and allocations with {len(top_coins)} coins")

        except Exception as e:
            self.log_activity(f"Error updating trade table: {str(e)}")

    def update_coin_data(self):
        """Update coin data from Binance API using 600 5-minute candles"""
        
        def update_in_thread():
            try:
            # Define blocklist of coins to exclude
                blocklist = {"USDCUSDT", "FDUSDUSDT", "TUSDUSDT", "USDPUSDT"}

        # Calculate time range for 600 5-minute candles
                end_time = datetime.now()
                days_to_analyze = int(self.days_to_analyze.get())
                required_candles = days_to_analyze * 24 * 12  # days * hours * 12 (5-min intervals per hour)
                start_time = end_time - timedelta(days=days_to_analyze)# Get 605 candles

                self.log_activity(f"\n=== Fetching data for {days_to_analyze} days ===")
                self.log_activity(f"Start time: {start_time}")
                self.log_activity(f"End time: {end_time}")
                self.log_activity(f"Required candles: {required_candles}")


                # Clear existing data
                temp_coin_data = {}  # Use temporary dictionary
                processed_count = 0
  
                exchange_info = self.client.get_exchange_info()
                trading_pairs = {s['symbol']: s['status'] for s in exchange_info['symbols'] 
                                if s['status'] == "TRADING"}
                tickers = self.client.get_ticker()

                volume_sorted_tickers = sorted(
                    [t for t in tickers if t['symbol'].endswith('USDT') and t['symbol'] in trading_pairs],
                    key = lambda x: float(x['quoteVolume']),
                    reverse = True
                )[:50]

                self.log_activity("\n=== Top 50 USDT Pairs by Volume ===")
                self.log_activity("\nNo.  | Symbol      | Last 5 Volume | Previous Volume | X FACTOR |    DIF      |      DEA     | DIF > DEA")
                self.log_activity("-" * 90)

                for rank, ticker in enumerate(volume_sorted_tickers, 1):
                    symbol = ticker['symbol']
            
                    if symbol in blocklist:
                        self.log_activity(f"Skipping blocklisted coin: {symbol}")
                        continue

                    try:
                        if self.check_parameter_button is False and self.running is True:
                            current_price = float(ticker['lastPrice'])
                            price_change = float(ticker['priceChangePercent'])


                            klines = self.client.get_historical_klines(
                                symbol,
                                Client.KLINE_INTERVAL_5MINUTE,
                                start_str=start_time.strftime('%Y-%m-%d %H:%M:%S'),
                                end_str=end_time.strftime('%Y-%m-%d %H:%M:%S')
                            )

                            self.log_activity(f"Processing {symbol} with {len(klines)} candles..")

                            

                            analyze_last_candels = int(self.last_candels.get())
                        # Split into main group (595) and last 5 candles
                            main_klines = klines[:-analyze_last_candels]
                            last_klines = klines[-analyze_last_candels:]

                        # Calculate volumes
                            main_volumes = [float(k[7]) for k in main_klines]  # Quote asset volume (USDT)
                            last_volumes = [float(k[7]) for k in last_klines]

                            main_avg_volume = sum(main_volumes) / len(main_volumes)
                            last_avg_volume = sum(last_volumes) / len(last_volumes)

                            self.log_activity(f"Main Avg Volume {len(main_klines)} for {symbol}: {self.format_volume(last_avg_volume)}")
                            self.log_activity(f"Last Avg Volume {len(last_klines)} for {symbol}: {self.format_volume(last_avg_volume)}")
                        

                    # Calculate x_factor using the new volume comparison
                            x_factor = last_avg_volume / main_avg_volume if main_avg_volume > 0 else 0

                    # Calculate MACD
                            close_prices = pd.Series([float(k[4]) for k in klines])
                            macd, signal = self.calculate_macd(close_prices)

                        # Store data
                            self.coin_data[symbol] = {
                                '24h_volume': last_avg_volume,
                                'avg_volume': main_avg_volume,
                                'current_price': current_price,
                                'price_change': price_change,
                                'x_factor': x_factor,
                                'macd': macd,
                                'signal': signal
                            }

                    # Format for display
                            formatted_last = self.format_volume(last_avg_volume)
                            formatted_main = self.format_volume(main_avg_volume)
                            dif_dea_status = "Yes" if macd > signal else "No"

                            self.log_activity(
                                f"{rank:4d} | "
                                f"{symbol:<11} | "
                                f"{formatted_last:>15} USDT | "
                                f"{formatted_main:>15} USDT | "
                                f"{x_factor:>8.2f}x | "
                                f"{macd:>10.4f} | "
                                f"{signal:>10.4f} | "
                                f"{dif_dea_status:>9}"
                            )

                            processed_count += 1
                        else:
                            self.check_parameter_button = False
                            break

                    except Exception as e:
                        self.log_activity(f"Error processing {symbol}: {str(e)}")
                        continue

                # Update coin_data in main thread
                def update_main():
                    self.coin_data = temp_coin_data
                    self.update_trade_table()
                    self.log_activity(f"\n=== Analysis Summary ===")
                    self.log_activity(f"Total coins processed: {processed_count}")
                    
                    if temp_coin_data:
                        x_factors = [data['x_factor'] for data in temp_coin_data.values()]
                        self.log_activity(f"X Factor range: {min(x_factors):.2f} to {max(x_factors):.2f}")


                self.log_activity(f"\n=== Analysis Summary ===")
                self.log_activity(f"Total coins processed: {processed_count}")
                if self.coin_data:
                    x_factors = [data['x_factor'] for data in self.coin_data.values()]
                    self.log_activity(f"X Factor range: {min(x_factors):.2f} to {max(x_factors):.2f}")

                # Schedule update in main thread
                if self.running:
                    self.root.after(0, update_main)

            except Exception as e:
                error_msg = f"Error updating coin data: {str(e)}"
                self.log_activity(error_msg)
                raise Exception(error_msg)
    
        # Start update in separate thread
        update_thread = threading.Thread(target=update_in_thread)
        update_thread.daemon = True
        update_thread.start()

    def calculate_plan_b_stop_loss(self, buy_price, current_price, highest_price, stop_loss):
        """Calculate dynamic stop loss for Plan B based on price increase percentage"""
        try:
            #Calculate Price increase percentge from buy price
            price_increase_percent = ((current_price - buy_price) / buy_price) * 100
            
            threshold_stop_loss = float(1 - stop_loss/100) 
            
            # base stop loss (5% lower than buy price)
            base_stop = buy_price * threshold_stop_loss
            price_difference = highest_price - buy_price

            # Different formulas Based on price increase percentage 
            if price_increase_percent <= 10:
                # When increase <= 10%
                stop_loss = base_stop + price_difference
            
            elif price_increase_percent <= 12:
                # when increase > 10% and <=12%
                deduction = buy_price * 0.01 # 1% of buy price 
                stop_loss = base_stop + price_difference - deduction
            
            elif price_increase_percent <= 15:
                #when increase > 12% and <= 15%
                deduction = buy_price * 0.02 # 2% of buy price
                stop_loss = base_stop + price_difference -deduction
            
            elif price_increase_percent <= 20:
                # when increase > 15% and <= 20%
                deduction = buy_price * 0.04 # 4% of buy price
                stop_loss = base_stop + price_difference -deduction
            
            elif price_increase_percent <= 30:
                # when increase > 20% and <= 30%
                deduction = buy_price * 0.06 # 6% of buy price
                stop_loss = base_stop + price_difference -deduction
            
            elif price_increase_percent <= 40:
                # when increase > 30% and <= 40%
                deduction = buy_price * 0.09 # 9% of buy price
                stop_loss = base_stop + price_difference - deduction
            
            else:
                # when increase > 40%
                deduction = buy_price * 0.13
                stop_loss = base_stop + price_difference - deduction

            self.log_activity(
                f"\nPlan B Stop Loss Calculation:\n"
                f"Buy Price: {buy_price:.8f}\n"
                f"Highest Price: {highest_price:.8f}\n"
                f"Current Price: {current_price:.8f}\n"
                f"price Increase: {price_increase_percent:.2f}%\n"
                f"Stop Loss: {stop_loss:.8f}\n"
                f"stop Loss %: {((stop_loss -current_price)/current_price*100):.2f}% from current price"
            )

            return stop_loss
        except Exception as e:
            self.log_activity(f"Error calculating Plan B Stop Loss: {str(e)}")
            return buy_price * float(1 - threshold_stop_loss) # Return default 5% stop loss in case of error
        

    def update_trades(self):
        try:
            # Create a list of symbols to process to avoid dictionary modification during iteration
            symbols_to_process = list(self.coin_data.keys())
            
            for symbol in symbols_to_process:
                try:
                    data = self.coin_data[symbol]
                    
                    # Check for selling conditions
                    if symbol in self.active_trades:
                        trade = self.active_trades[symbol]
                        current_price = data['current_price']
                        buy_price = trade['buy_price']
                        entry_time = trade['entry_time']
                        highest_price = trade.get('highest_price', buy_price)
                        
                        # Track the highest price for the trade
                        if 'highest_price' not in trade or current_price > trade['highest_price']:
                            trade['highest_price'] = current_price
                        
                        highest_price = trade.get('highest_price', buy_price)
                        trade['highest_price_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        
                        # Sell if current price drops below the highest price by the specified percentage
                        if self.selling_plan.get() == "Plan A":
                            self.log_activity("Plan A selected")
                            if current_price < highest_price * (1 - float(self.sell_lower_top.get()) / 100):
                                self.log_activity(f"Selling {symbol} - Price dropped below {self.sell_lower_top.get()}% of the highest price")
                                self.sell_coin(symbol, current_price)
                                continue
                            
                            # Sell if price drops below the buy price by the specified percentage
                            if current_price < buy_price * (1 - float(self.sell_lower_buy.get()) / 100):
                                self.log_activity(f"Selling {symbol} - Price dropped below {self.sell_lower_buy.get()}% of the buy price")
                                self.sell_coin(symbol, current_price)
                                continue
                        
                        elif self.selling_plan.get() == "Plan B":
                            self.log_activity(
                            f"\nChecking Plan B conditions for {symbol}:\n"
                            f"Current Price: {current_price:.8f}\n"
                            f"Buy Price: {buy_price:.8f}\n"
                            f"Highest Price: {highest_price:.8f}"
                        )
                            
                                # Calculate time elapsed
                            time_elapsed = (datetime.now() - entry_time).total_seconds() / 3600
                            time_limit = float(self.plan_b_time_limit.get())


                                # Check time limit first
                            if time_elapsed >= time_limit:
                                self.log_activity(
                                    f"\nSelling {symbol} - Time limit ({time_limit} hours) reached\n"
                                    f"Entry Time: {entry_time}\n"
                                    f"Current Time: {datetime.now()}\n"
                                    f"Current Price: {current_price:.8f}"
                                )
                                self.sell_coin(symbol, current_price)
                                continue                            

                            price_increase = float(self.plan_b_price_increase.get()) / 100
                            stop_loss = self.calculate_plan_b_stop_loss(buy_price, current_price, highest_price , float(self.plan_b_stop_loss.get()))
                            self.log_activity(
                            f"Stop Loss Check:\n"
                            f"Stop Loss Level: {stop_loss:.8f}\n"
                            f"Current Price: {current_price:.8f}\n"
                            f"Take Profit Level: {buy_price * (1 + price_increase):.8f}"
                        )

                            if current_price >= buy_price * (1 + price_increase):
                                self.log_activity(f"Selling {symbol} - Price increased by {price_increase * 100}%")
                                self.sell_coin(symbol, current_price)
                                continue

                            elif current_price <= stop_loss:
                                self.log_activity(
                                    f"\nSelling {symbol} - Price dropped below dynamic stop loss\n"
                                    f"Stop Loss: {stop_loss:.8f}\n"
                                    f"Current Price: {current_price:.8f}\n"
                                )
                                self.sell_coin(symbol, current_price)
                                continue
                        
                        elif self.selling_plan.get() == "Plan C":
                            self.log_activity("Plan C selected")
                            duration = float(self.plan_c_duration.get())
                            initial_drop = float(self.plan_c_initial_drop.get()) / 100
                            later_drop = float(self.plan_c_later_drop.get()) / 100
                            time_elapsed = (datetime.now() - trade['entry_time']).total_seconds() / 3600
                            if time_elapsed <= duration and current_price <= highest_price * (1 - initial_drop):
                                self.log_activity(f"Selling {symbol} - Price dropped by {initial_drop * 100}% within {duration} hours")
                                self.sell_coin(symbol, current_price)
                            elif time_elapsed > duration and current_price <= highest_price * (1 - later_drop):
                                self.log_activity(f"Selling {symbol} - Price dropped by {later_drop * 100}% after {duration} hours")
                                self.sell_coin(symbol, current_price)
                    
                    # Check for buying conditions only if buying is enabled and coin is not sold
                    if self.buying_enabled:
                        # First check if the coin is in the coin allocations section
                        coin_found = False
                        allocation_key = None
                        for i in range(1, 5):
                            key = f"coin{i}"
                            if self.coin_names[key].get() + "USDT" == symbol:
                                coin_found = True
                                allocation_key = key
                                break
                        
                        if not coin_found:
                            continue  # Skip this coin if it's not in allocations
                        
                        if not allocation_key:
                            continue  # Skip if no allocation found
                        
                        x_factor_threshold = float(self.x_factor.get())
                        x_factor = data['x_factor']
                        macd = data['macd']
                        signal = data['signal']
                        price_change = float(data.get('price_change', 0))
                        price_change_threshold = float(self.price_change_threshold.get())
                    
                        # Log buying conditions for debugging
                        self.log_activity(
                            f"\nChecking buy conditions for {symbol}:\n"
                            f"X Factor: {x_factor:.2f} (Threshold: {x_factor_threshold})\n"
                            f"MACD: {macd:.8f} | Signal: {signal:.8f}\n"
                            f"Price Change: {price_change:.2f}% (Threshold: {price_change_threshold}%)\n"
                            f"Active Trades: {len(self.active_trades)}/4\n"
                            f"Sold Coins: {symbol in self.sold_coins}"
                        )
                        
                        if (x_factor >= x_factor_threshold and  # Changed from x_factor > x_factor_threshold
                            macd > signal and
                            price_change >= price_change_threshold and
                            len(self.active_trades) < 4 and
                            symbol not in self.sold_coins):
                            
                            self.log_activity(
                                f"All buy conditions met for {symbol}:\n"
                                f"- X Factor condition met: {x_factor:.2f} >= {x_factor_threshold}\n"
                                f"- MACD > Signal condition met: {macd:.8f} > {signal:.8f}\n"
                                f"- Price change condition met: {price_change:.2f}% >= {price_change_threshold}%"
                                )
                            self.buy_coin(symbol, data['current_price'])
                        else:
                            self.log_activity(
                                "Buy conditions not met for {symbol}:\n"
                                f"- X Factor: {'✓' if x_factor >= x_factor_threshold else '✗'}\n"
                                f"- MACD > Signal: {'✓' if macd > signal else '✗'}\n"
                                f"- Price Change: {'✓' if price_change >= price_change_threshold else '✗'}\n"
                                f"- Not in Active Trades: {'✓' if len(self.active_trades) < 4 else '✗'}\n"
                                f"- Not Sold Today: {'✓' if symbol not in self.sold_coins else '✗'}"
                                )
                    if self.running == True:
                        # Schedule next update in 1 second if bot is running
                        if hasattr(self, 'root') and self.running:
                            self.root.after(1000, self.update_trades)

                except Exception as e:
                    self.log_activity(f"Error processing {symbol}: {str(e)}")
                    continue
        
        except Exception as e:
            error_msg = f"Error updating trades: {str(e)}"
            self.log_activity(error_msg)
            print(error_msg)



    def remove_active_trade(self, symbol):
        """Remove a specific trade from active_trades.json file"""
        try:
            # Check if file exists
            if os.path.exists('active_trades.json'):
                # Load current active trades
                with open('active_trades.json', 'r') as f:
                    active_trades = json.load(f)
                
                # Remove the trade if it exists
                if symbol in active_trades:
                    del active_trades[symbol]
                    self.log_activity(f"Removed {symbol} from active trades file")
                    
                    # Save updated trades back to file
                    with open('active_trades.json', 'w') as f:
                        json.dump(active_trades, f)
                    
                    # Update GUI elements
                    self.update_active_trade_dropdown()
                    self.update_monitoring()
                    self.update_trade_table()
                    
                    # Remove from allocations
                    for i in range(1, 5):
                        coin_key = f"coin{i}"
                        if self.coin_names[coin_key].get() + "USDT" == symbol:
                            self.coin_names[coin_key].set("")
                            self.coin_allocations[coin_key].set("0")
                            self.price_labels[coin_key].config(text="0.00000000 USDT")
                            self.usdt_values[coin_key].config(text="0.00 USDT")
                            break
                    
                    # Update total allocation and USDT values
                    total_allocation = sum(float(v.get()) for v in self.coin_allocations.values())
                    self.total_allocation_label.config(text=f"{total_allocation:.2f}%")
                    
                    self.log_activity(f"Successfully removed {symbol} from all tracking systems")
                    return True
                else:
                    self.log_activity(f"Trade {symbol} not found in active trades file")
                    return False
                    
        except Exception as e:
            error_msg = f"Error removing {symbol} from active trades: {str(e)}"
            self.log_activity(error_msg)
            messagebox.showerror("Error", error_msg)
            return False


            
    def save_trade_history(self, symbol, buy_price, sell_price, quantity, profit):
        """Save trade history and update profit/loss graph"""
        try:
            # Add trade to history with timestamp
            buy_time = self.active_trades[symbol]['entry_time']
            sell_time = datetime.now()

                # Get highest price data from active trade
            highest_price = self.active_trades[symbol].get('highest_price', buy_price)
            highest_price_time = self.active_trades[symbol].get('highest_price_time', buy_time.strftime('%Y-%m-%d %H:%M:%S'))

            # Calculate duration
            duration = sell_time - buy_time
            hours = duration.seconds // 3600
            minutes = (duration.seconds % 3600) // 60
            
            trade_data = {
                'timestamp': datetime.now(),
                'symbol': symbol,
                'buy_time': buy_time,
                'sell_time': sell_time,
                'buy_price': buy_price,
                'sell_price': sell_price,
                'highest_price': highest_price,
                'highest_price_time': highest_price_time,
                'quantity': quantity,
                'profit': profit,
                'duration': f"{hours}h {minutes}m"  # Store duration as string
            }
            # Append to trade history
            if not hasattr(self, 'trade_history'):
                self.trade_history = []
            self.trade_history.append(trade_data)
            
            # Save trade history to file
            self.save_trade_data()
            
            # Update graph
            self.update_graph()

            # Log the trade
            self.log_activity(
                f"\nTrade completed for {symbol}:\n"
                f"Buy Time: {buy_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"Sell Time: {sell_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"Duration: {hours}h {minutes}m\n"
                f"Buy Price: {buy_price:.8f}\n"
                f"Sell Price: {sell_price:.8f}\n"
                f"Highest Price: {highest_price:.8f}\n"
                f"Highest Price Time: {highest_price_time}\n"
                f"Quantity: {quantity:.8f}\n"
                f"Profit/Loss: {profit:.2f} USDT"
            )
                    
        except Exception as e:
            error_msg = f"Error updating trade history: {str(e)}"
            print(error_msg)
            self.log_activity(error_msg)

    def validate_binance_trade(self, symbol, trade):
        """Validate if trade exists on Binance account"""
        try:
            # Get account balances
            account = self.client.get_account()
            asset = symbol.replace('USDT', '')
            
            # Check if asset exists with correct quantity
            actual_balance = float(next(
                (asset_info['free'] for asset_info in account['balances'] 
                if asset_info['asset'] == asset),
                0
            ))
            
            # Get current price
            ticker = self.client.get_ticker(symbol=symbol)
            current_price = float(ticker['lastPrice'])
            
            # Calculate USDT value
            usdt_value = actual_balance * current_price
            
            # Verify trade is valid
            if actual_balance >= 0.00000001 and usdt_value >= 1:
                # Get trade history to verify buy order
                trades = self.client.get_my_trades(symbol=symbol)
                if trades:
                    buy_trades = [t for t in trades if t['isBuyer']]
                    if buy_trades:
                        latest_buy = max(buy_trades, key=lambda x: x['time'])
                        # Update trade data with current values
                        trade['quantity'] = actual_balance
                        trade['current_price'] = current_price
                        trade['cost_in_usdt'] = usdt_value
                        return True
                else:
                    self.remove_active_trade(symbol)
                    
            return False
            
        except Exception as e:
            self.log_activity(f"Error validating {symbol} trade: {str(e)}")
            return False

    def save_active_trades_to_file(self):
        """Save active trades to file with additional metadata"""
        try:
            serializable_trades = {}
            for symbol, trade in self.active_trades.items():
                trade_copy = trade.copy()
                if 'entry_time' in trade_copy:
                    trade_copy['entry_time'] = trade_copy['entry_time'].strftime('%Y-%m-%d %H:%M:%S')
                serializable_trades[symbol] = trade_copy
                
            with open('active_trades.json', 'w') as f:
                json.dump(serializable_trades, f, indent=2)
                
            self.log_activity(f"Saved {len(serializable_trades)} active trades to file")
            
        except Exception as e:
            self.log_activity(f"Error saving active trades: {str(e)}")


    def load_active_trades_from_file(self):
        """Load and validate active trades from file"""
        try:
            if os.path.exists('active_trades.json'):
                with open('active_trades.json', 'r') as f:
                    loaded_trades = json.load(f)
                    
                valid_trades = {}
                self.log_activity("\n=== Validating Saved Trades ===")
                
                for symbol, trade in loaded_trades.items():
                    try:
                        # Convert entry_time back to datetime
                        if 'entry_time' in trade:
                            trade['entry_time'] = datetime.strptime(
                                trade['entry_time'], 
                                '%Y-%m-%d %H:%M:%S'
                            )
                        
                        # Validate trade exists on Binance
                        if self.validate_binance_trade(symbol, trade):
                            valid_trades[symbol] = trade
                            self.log_activity(
                                f"Validated {symbol}:\n"
                                f"Quantity: {trade['quantity']:.8f}\n"
                                f"Current Price: {trade['current_price']:.8f}\n"
                                f"USDT Value: {trade['cost_in_usdt']:.2f}"
                            )
                        else:
                            self.log_activity(f"Trade {symbol} not found on Binance - removing from active trades")
                            
                    except Exception as e:
                        self.log_activity(f"Error validating {symbol}: {str(e)}")
                        continue
                
                self.active_trades = valid_trades
                self.log_activity(f"\nLoaded {len(valid_trades)} valid active trades")
                
                # Update UI
                self.update_monitoring()
                self.update_active_trade_dropdown()
                self.update_usdt_in_trade()
                
        except Exception as e:
            self.log_activity(f"Error loading active trades: {str(e)}")

    def validate_and_set_allocation(self):
        """Validate and set coin allocations"""
        try:
            # Get data from coin names and allocations directly
            table_data = []
            for i in range(1, 5):
                coin_key = f"coin{i}"
                coin_name = self.coin_names[coin_key].get()
                if coin_name:
                    symbol = coin_name + "USDT"
                    table_data.append(symbol)
            
            if not table_data:
                messagebox.showwarning("Warning", "No coins data available in allocations!")
                return
            
            # Set coin names for top 4 coins from table
            for i, symbol in enumerate(table_data[:4], 1):
                coin_key = f"coin{i}"
                coin_name = symbol.replace('USDT', '')  # Remove USDT from symbol
                self.coin_names[coin_key].set(coin_name)
                
                # Get and update current price
                if symbol in self.coin_data:
                    current_price = self.coin_data[symbol]['current_price']
                    self.price_labels[coin_key].config(text=f"{current_price:.8f} USDT")
                    
                    # Set default allocation if not set (25% each)
                    if float(self.coin_allocations[coin_key].get()) == 0:
                        self.coin_allocations[coin_key] # Default 25% each
            
            # Calculate total allocation
            total_allocation = sum(float(v.get()) for v in self.coin_allocations.values())
            if total_allocation > 100:
                raise ValueError("Total allocation cannot exceed 100%")
            
            # Calculate USDT values
            total_balance_account = float(self.free_usdt.get())
            remaining_usdt = total_balance_account * ((100 - total_allocation) / 100)
            allocated_usdt = total_balance_account - remaining_usdt
            
            # Log allocations
            self.log_activity("\n=== Updated Coin Allocations ===")
            for i, symbol in enumerate(table_data[:4], 1):
                coin_key = f"coin{i}"
                allocation_percent = float(self.coin_allocations[coin_key].get())
                usdt_value = total_balance_account * (allocation_percent / 100)
                
                # Update USDT value label
                self.usdt_values[coin_key].config(text=f"{usdt_value:.2f} USDT")
                
                # Log allocation details
                self.log_activity(
                    f"Slot {i} - {symbol}: "
                    f"Price: {self.coin_data[symbol]['current_price']:.8f} USDT | "
                    f"X Factor: {self.coin_data[symbol]['x_factor']:.2f} | "
                    f"Allocation: {allocation_percent:.2f}% | "
                    f"Value: {usdt_value:.2f} USDT"
                )
            
            # Update total labels
            self.total_allocation_label.config(text=f"{total_allocation:.2f}%")
            self.total_usdt_label.config(text=f"{allocated_usdt:.2f} / {total_balance_account:.2f} USDT")
            
            # Log remaining funds
            self.log_activity(f"\nUnallocated: {100 - total_allocation:.2f}% | {remaining_usdt:.2f} USDT")
            
            messagebox.showinfo("Success", 
                              f"Coin allocations updated successfully!\n"
                              f"Total allocated: {total_allocation:.2f}%\n"
                              f"Remaining: {100 - total_allocation:.2f}%")
            
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid allocation value: {str(e)}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to set allocation: {str(e)}")
            self.log_activity(f"Error in validate_and_set_allocation: {str(e)}")

    def _on_mousewheel_y(self, event):
        """Handle vertical mousewheel scrolling"""
        try:
            delta = int(-1*(event.delta/120))
            self.main_canvas.yview_scroll(delta, "units")
        except Exception as e:
            print(f"Error handling vertical mousewheel: {e}")

    def _on_mousewheel_x(self, event):
        """Handle horizontal mousewheel scrolling (with Shift key)"""
        try:
            delta = int(-1*(event.delta/120))
            self.main_canvas.xview_scroll(delta, "units")
        except Exception as e:
            print(f"Error handling horizontal mousewheel: {e}")

    def update_account_balance(self):
        """Update account USDT balance from live Binance network"""
        try:
            if not self.client:
                if not (self.api_key and self.api_secret):
                    self.log_activity("API keys not found. Please set API keys first.")
                    messagebox.showerror("Error", "Please set your Binance API keys first")
                    return 0
                
                try:
                    # Initialize client for live network
                    self.client = Client(self.api_key, self.api_secret)
                except Exception as e:
                    self.log_activity(f"Failed to initialize Binance client: {str(e)}")
                    return 0

            # Test API connection
            try:
                # Test basic connection
                self.client.ping()
                
                # Try to get account information
                response = self.client.get_account()
                
                # Find USDT balance
                usdt_balance = next((
                    float(asset['free']) 
                    for asset in response['balances'] 
                    if asset['asset'] == 'USDT'
                ), 0)
                
                # Update GUI
                self.free_usdt.set(f"{usdt_balance:.2f}")
                self.log_activity(f"Successfully connected to Binance")
                self.log_activity(f"USDT Balance: {usdt_balance:.2f}")
                
                # Store for later use
                self.available_usdt = usdt_balance
                return usdt_balance
                
            except Exception as e:
                error_msg = str(e).lower()
                if "api-key" in error_msg or "permission" in error_msg:
                    detailed_msg = (
                        "Please enable these permissions on Binance:\n"
                        "1. Enable Reading\n"
                        "2. Enable Spot & Margin Trading\n"
                        "3. Enable Universal Transfer\n\n"
                        "Also ensure:\n"
                        "- Your IP is whitelisted\n"
                        "- API key restrictions are correct"
                    )
                    self.log_activity(detailed_msg)
                    messagebox.showerror("API Permission Error", detailed_msg)
                else:
                    self.log_activity(f"Account access error: {str(e)}")
                return 0

        except Exception as e:
            self.log_activity(f"Critical error accessing account: {str(e)}")
            return 0


    def send_email(self, subject, body):
        """Send email notification with better validation"""
        try:
            # First check if email notifications are enabled
            if not self.email_enabled.get():
                self.log_activity("Email notifications are disabled")
                return False

            # Validate required email settings
            notification_email = self.notification_email.get().strip()
            smtp_username = self.smtp_username.get().strip()
            smtp_password = self.smtp_password.get().strip()

            # Check if any required email settings are missing
            if not all([notification_email, smtp_username, smtp_password]):
                self.log_activity("Email configuration incomplete - skipping email notification")
                # Log which specific settings are missing
                if not notification_email:
                    self.log_activity("Missing notification email address")
                if not smtp_username:
                    self.log_activity("Missing SMTP username")
                if not smtp_password:
                    self.log_activity("Missing SMTP password")
                return False

            # Create message
            msg = MIMEMultipart()
            msg['From'] = smtp_username
            msg['To'] = notification_email
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))
            
            # Connect to SMTP server with detailed error handling
            self.log_activity(f"Connecting to SMTP server {self.smtp_server}...")
            server = smtplib.SMTP(self.smtp_server, self.smtp_port, timeout=10)
            
            # Start TLS
            self.log_activity("Starting TLS connection...")
            server.starttls()
            
            # Login
            self.log_activity("Attempting SMTP login...")
            server.login(smtp_username, smtp_password)
            
            # Send email
            self.log_activity("Sending email...")
            server.send_message(msg)
            server.quit()
            
            self.log_activity(f"Email sent successfully to {notification_email}")
            return True
                
        except smtplib.SMTPAuthenticationError:
            error_msg = "SMTP Authentication failed. Please check your username and password."
            self.log_activity(error_msg)
            return False
        except smtplib.SMTPException as e:
            error_msg = f"SMTP error occurred: {str(e)}"
            self.log_activity(error_msg)
            return False
        except Exception as e:
            error_msg = f"Failed to send email: {str(e)}"
            self.log_activity(error_msg)
            return False

    def test_email(self):
        """Test email configuration with missing data handling"""
        try:
            # First check if email notifications are enabled
            if not self.email_enabled.get():
                self.log_activity("Email notifications are disabled - enable them first")
                messagebox.showwarning("Warning", "Please enable email notifications first")
                return

            # Validate required email settings
            notification_email = self.notification_email.get().strip()
            smtp_username = self.smtp_username.get().strip()
            smtp_password = self.smtp_password.get().strip()

            # Check if any required settings are missing
            missing_fields = []
            if not notification_email:
                missing_fields.append("Notification Email")
            if not smtp_username:
                missing_fields.append("SMTP Username")
            if not smtp_password:
                missing_fields.append("SMTP Password")

            if missing_fields:
                error_msg = "Missing required email settings:\n- " + "\n- ".join(missing_fields)
                self.log_activity(error_msg)
                messagebox.showwarning("Incomplete Configuration", error_msg)
                return

            self.log_activity("\n=== Testing Email Configuration ===")
            self.log_activity(f"SMTP Server: {self.smtp_server}")
            self.log_activity(f"SMTP Port: {self.smtp_port}")
            self.log_activity(f"Username: {smtp_username}")
            self.log_activity(f"To: {notification_email}")
            
            # Test SMTP connection first
            if not self.check_smtp_connection():
                messagebox.showerror("Connection Error", "Failed to connect to SMTP server")
                return

            # Send test email
            success = self.send_email(
                "CryptoBot Test Email",
                "This is a test email from your CryptoBot.\n"
                "If you received this, email notifications are working correctly.\n"
                f"Sent at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )
            
            if success:
                messagebox.showinfo(
                    "Success", 
                    "Test email sent successfully!\n"
                    f"Please check {notification_email} for the test email."
                )
                self.log_activity("Test email sent successfully")
            else:
                self.log_activity("Failed to send test email")
                
        except Exception as e:
            error_msg = f"Error testing email configuration: {str(e)}"
            self.log_activity(error_msg)
            messagebox.showerror("Error", error_msg)

    def save_email_config(self):
        """Save email configuration"""
        try:
            # Read existing config
            config_lines = []
            api_key_line = f"API_KEY={self.api_key}"
            api_secret_line = f"API_SECRET={self.api_secret}"
            
            if os.path.exists('config.txt'):
                with open('config.txt', 'r') as f:
                    for line in f:
                        if not any(line.startswith(x) for x in ['EMAIL=', 'SMTP_USER=', 'SMTP_PASS=', 'EMAIL_ENABLED=', 'API_KEY=', 'API_SECRET=']):
                            config_lines.append(line.strip())
            
            # Add API keys and email config
            config_lines.extend([
                api_key_line,
                api_secret_line,
                f"EMAIL={self.notification_email.get()}",
                f"SMTP_USER={self.smtp_username.get()}",
                f"SMTP_PASS={self.smtp_password.get()}",
                f"EMAIL_ENABLED={self.email_enabled.get()}"
            ])
            
            # Save to file
            with open('config.txt', 'w') as f:
                f.write('\n'.join(config_lines))
                
            messagebox.showinfo("Success", "Email configuration saved successfully!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save email configuration: {str(e)}")

    def update_graph(self):
        """Update the profit/loss graph with all bars going upward"""
        try:
            # Load trade history from file
            if os.path.exists('trade_history.json'):
                with open('trade_history.json', 'r') as f:
                    loaded_history = json.load(f)
                    
                # Convert back to proper format
                self.trade_history = []
                for trade in loaded_history:
                    trade['timestamp'] = datetime.strptime(trade['timestamp'], '%Y-%m-%d %H:%M:%S')
                    self.trade_history.append(trade)
            
            if not self.trade_history and not self.active_trades:
                return
                
            # Convert trade history to DataFrame
            df = pd.DataFrame(self.trade_history) if self.trade_history else pd.DataFrame()
            
            # Add current unrealized profits from active trades
            if self.active_trades:
                current_trades = []
                for symbol, trade in self.active_trades.items():
                    try:
                        if symbol in self.coin_data and 'current_price' in self.coin_data[symbol]:
                            current_price = self.coin_data[symbol]['current_price']
                            unrealized_profit = (current_price - trade['buy_price']) * trade['quantity']
                            current_trades.append({
                                'timestamp': datetime.now(),
                                'profit': unrealized_profit
                            })
                    except Exception as e:
                        self.log_activity(f"Error calculating unrealized profit for {symbol}: {str(e)}")
                        continue
                
                # Add active trades to DataFrame
                if current_trades:
                    active_df = pd.DataFrame(current_trades)
                    df = pd.concat([df, active_df]) if not df.empty else active_df
            
                if df.empty:
                    return
                
            # Get last 30 days of data including today
            thirty_days_ago = datetime.now() - timedelta(days=30)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df[df['timestamp'] >= thirty_days_ago]
            
            # Group by date and calculate daily profits
            df['date'] = df['timestamp'].dt.date
            daily_profit = df.groupby('date')['profit'].sum()
            
            # Create a complete date range including today
            today = datetime.now().date()
            date_range = pd.date_range(thirty_days_ago.date(), today)
            
            # Reindex with complete date range and fill missing values with 0
            daily_profit = daily_profit.reindex(date_range, fill_value=0)
            
            # Update graph
            self.ax.clear()
            
            # Create bars with different colors but all going upward
            for i, (date, profit) in enumerate(daily_profit.items()):
                # Use absolute value to make all bars go up
                bar_height = abs(profit)
                
                if profit >= 0:
                    # Positive profit - green bar
                    self.ax.bar(i, bar_height, color='green', alpha=0.6)
                else:
                    # Negative profit - red bar but still going up
                    self.ax.bar(i, bar_height, color='red', alpha=0.6)
                
                # Add value labels on top of bars
                if profit != 0:
                    # Always place label above bar
                    self.ax.text(i, bar_height + 0.1,
                               f'{profit:+.2f}',  # Add + sign for positive values
                               ha='center',
                               va='bottom',
                               fontsize=8,
                               color='green' if profit >= 0 else 'red')

            # Customize graph
            self.ax.set_title('Daily Profit/Loss (Last 30 Days)', pad=15)
            self.ax.set_xlabel('Date')
            self.ax.set_ylabel('Profit/Loss (USDT)')
            
            # Add grid for better readability
            self.ax.grid(True, linestyle='--', alpha=0.7)
            
            # Format x-axis dates
            self.ax.set_xticks(range(len(daily_profit)))
            self.ax.set_xticklabels([d.strftime('%Y-%m-%d') for d in daily_profit.index],
                                   rotation=45,
                                   ha='right')

            # Calculate totals for summary box
            total_realized = sum(t['profit'] for t in self.trade_history)
            total_unrealized = sum((self.coin_data.get(symbol, {}).get('current_price', 0) - trade['buy_price']) 
                                  * trade['quantity'] for symbol, trade in self.active_trades.items())
            total_profit = total_realized + total_unrealized
            
            # Add summary box with colors
            summary_text = (
                f'Total P/L: {total_profit:+.2f} USDT\n'  # Add + sign
                f'Realized: {total_realized:+.2f} USDT\n'  # Add + sign
                f'Unrealized: {total_unrealized:+.2f} USDT'  # Add + sign
            )
            
            # Color box based on total profit
            box_color = 'lightgreen' if total_profit >= 0 else 'lightcoral'
            self.ax.text(0.02, 0.95, summary_text,
                        transform=self.ax.transAxes,
                        bbox=dict(facecolor=box_color, alpha=0.5),
                        verticalalignment='top')
            
            # Adjust layout and draw
            self.figure.tight_layout()
            self.canvas.draw()
            
        except Exception as e:
            error_msg = f"Error updating graph: {str(e)}"
            print(error_msg)
            self.log_activity(error_msg)

    def calculate_macd(self, close_prices):
        """Calculate MACD using pandas"""
        try:
            df = pd.DataFrame({'close': close_prices})
            
            # Calculate EMAs
            exp12 = df['close'].ewm(span=12, adjust=False).mean()
            exp26 = df['close'].ewm(span=26, adjust=False).mean()
            
            # Calculate MACD line and signal line
            macd = exp12 - exp26
            signal = macd.ewm(span=9, adjust=False).mean()
            
            return macd.iloc[-1], signal.iloc[-1]
            
        except Exception as e:
            self.log_activity(f"Error calculating MACD: {str(e)}")
            return 0, 0

    def start_price_updates(self):
        """Start automatic price updates for allocation section and graph"""
        def schedule_price_update():
            if hasattr(self, 'root') and self.root:  # Check if root exists
                self.update_allocation_prices()
                self.price_update_after_id = self.root.after(self.price_update_interval, schedule_price_update)

        if hasattr(self, 'root') and self.root:  # Check if root exists
            self.price_update_after_id = self.root.after(0, schedule_price_update)

    def update_graph_timer(self):
        """Update graph every minute"""
        try:
            if hasattr(self, 'root') and self.root:  # Check if root exists
                self.update_graph()
                self.graph_update_after_id = self.root.after(60000, self.update_graph_timer)
        except Exception as e:
            self.log_activity(f"Error in graph update timer: {str(e)}")

    def update_allocation_prices(self):
        """Update current prices in allocation section every minute"""
        try:
            # Only update if we have coin data
            if self.coin_data:
                for i in range(1, 5):
                    coin_key = f"coin{i}"
                    coin_name = self.coin_names[coin_key].get()
                    if coin_name:
                        symbol = coin_name + "USDT"
                        if symbol in self       .coin_data:
                            current_price = self.coin_data[symbol]['current_price']
                            self.price_labels[coin_key].config(text=f"{current_price:.8f} USDT")
                            
                            # Update USDT value based on active trades
                            if symbol in self.active_trades:
                                trade = self.active_trades[symbol]
                                usdt_value = trade['quantity'] * current_price
                                self.usdt_values[coin_key].config(text=f"{usdt_value:.2f} USDT")
                            else:
                                self.usdt_values[coin_key].config(text="0.00 USDT")
            
            # Schedule next update
            self.root.after(self.price_update_interval, self.update_allocation_prices)
            
        except Exception as e:
            self.log_activity(f"Error updating allocation prices: {str(e)}")

    def save_trade_data(self):
        """Save trade history to file"""
        try:
            # Convert trade history to serializable format
            serializable_history = []
            for trade in self.trade_history:
                trade_copy = trade.copy()
                if isinstance(trade_copy['timestamp'], datetime):
                    trade_copy['timestamp'] = trade_copy['timestamp'].strftime('%Y-%m-%d %H:%M:%S')
                if isinstance(trade_copy['buy_time'], datetime):
                    trade_copy['buy_time'] = trade_copy['buy_time'].strftime('%Y-%m-%d %H:%M:%S')
                if isinstance(trade_copy['sell_time'], datetime):
                    trade_copy['sell_time'] = trade_copy['sell_time'].strftime('%Y-%m-%d %H:%M:%S')
                serializable_history.append(trade_copy)
                
            # Save to file
            with open('trade_history.json', 'w') as f:
                json.dump(serializable_history, f, indent=2)
                
            self.log_activity("Trade history saved successfully")
            
        except Exception as e:
            self.log_activity(f"Error saving trade history: {str(e)}")
            # Create new file if it doesn't exist
            with open('trade_history.json', 'w') as f:
                json.dump([], f)
            self.log_activity("Created new trade history file")

    def load_trade_data(self):
        """Load trade history from file"""
        try:
            if not os.path.exists('trade_history.json'):
                with open('trade_history.json', 'w') as f:
                    json.dump([], f)
                    
            if os.path.exists('trade_history.json'):
                with open('trade_history.json', 'r') as f:
                    loaded_history = json.load(f)
                    
                # Convert back to proper format
                self.trade_history = []
                for trade in loaded_history:
                    trade['timestamp'] = datetime.strptime(trade['timestamp'], '%Y-%m-%d %H:%M:%S')
                    self.trade_history.append(trade)
                    
                self.log_activity(f"Loaded {len(self.trade_history)} historical trades")
                # Update graph with loaded data
                self.update_graph()
            
        except Exception as e:
            self.log_activity(f"Error loading trade history: {str(e)}")

    def save_current_state(self):
        """Save current state including active trades and coin allocations"""
        try:
                # Prepare active trades for saving
            serializable_trades = {}
            for symbol, trade in self.active_trades.items():
                trade_copy = trade.copy()
                if 'entry_time' in trade_copy:
                    trade_copy['entry_time'] = trade_copy['entry_time'].strftime(
                        '%Y-%m-%d %H:%M:%S'
                    )
                serializable_trades[symbol] = trade_copy
            
            # Save active trades
            with open('active_trades.json', 'w') as f:
                json.dump(serializable_trades, f)
            
            # Save active trades
            self.save_trade_data()
            
            # Save coin allocations
            allocation_data = {
                'coin_names': {k: v.get() for k, v in self.coin_names.items()},
                'coin_allocations': {k: v.get() for k, v in self.coin_allocations.items()}
            }
            with open('coin_allocations.json', 'w') as f:
                json.dump(allocation_data, f)
                
            
            self.log_activity("Current state saved successfully")

            
        except Exception as e:
           self.log_activity(f"Error saving trading state: {str(e)}")

    def load_coin_allocations(self):
        """Load coin allocations and active trades from file"""
        try:
            if not os.path.exists('coin_allocations.json'):
                with open('coin_allocations.json', 'w') as f:
                    json.dump({'coin_names': {}, 'coin_allocations': {}}, f)
                    
            if not os.path.exists('active_trades.json'):
                with open('active_trades.json', 'w') as f:
                    json.dump({}, f)
                    
            if os.path.exists('coin_allocations.json'):
                with open('coin_allocations.json', 'r') as f:
                    allocation_data = json.load(f)
                    
                for k, v in allocation_data['coin_names'].items():
                    self.coin_names[k].set(v)
                for k, v in allocation_data['coin_allocations'].items():
                    self.coin_allocations[k].set(v)
                    
                self.log_activity("Coin allocations loaded successfully")
                
            if os.path.exists('active_trades.json'):
                with open('active_trades.json', 'r') as f:
                    self.active_trades = json.load(f)
                    
                self.log_activity("Active trades loaded successfully")
                
        except Exception as e:
            self.log_activity(f"Error loading state: {str(e)}")

    def format_volume(self, volume):
        """Format volume to K/M/B format"""
        try:
            if not isinstance(volume, (int, float)):
                return "0.00"
                
            if volume >= 1_000_000_000:  # Billion
                return f"{volume/1_000_000_000:.2f}B"
            elif volume >= 1_000_000:  # Million
                return f"{volume/1_000_000:.2f}M"
            elif volume >= 1_000:  # Thousand
                return f"{volume/1_000:.2f}K"
            else:
                return f"{volume:.2f}"
        except Exception as e:
            self.log_activity(f"Error formatting volume: {str(e)}")
            return "0.00"

    def on_interval_change(self, event):
        """Handle DIF/DEA interval change and recalculate top coins"""
        try:
            new_interval = self.volume_interval.get()
            self.log_activity(f"\n=== Changing DIF/DEA interval to: {new_interval} ===")
            
            # Get all current coins data
            tickers = self.client.get_ticker()
            end_time = datetime.now()
            start_time = end_time - timedelta(days=int(self.days_to_analyze.get()) + 26 + 9)
            selected_interval = self.interval_options[new_interval]
            x_factor_threshold = float(self.x_factor.get()) + 1.0
            
            # Store previous top coins for comparison
            previous_top_coins = set(k for k, _ in self.get_top_five_candidates())
            
            # Recalculate for all coins in coin_data
            updated_coins = []
            self.log_activity("Recalculating MACD values with new interval...")
            
            for symbol, data in self.coin_data.items():
                try:
                    ticker = next((t for t in tickers if t['symbol'] == symbol), None)
                    if ticker:
                        # Get historical data with new interval
                        klines = self.client.get_historical_klines(
                            symbol,
                            selected_interval,
                            start_str=start_time.strftime('%Y-%m-%d'),
                            end_str=end_time.strftime('%Y-%m-%d')
                        )
                        
                        if klines:
                            close_prices = [float(k[4]) for k in klines]
                            macd, signal = self.calculate_macd(close_prices)
                            
                            # Update coin data with new MACD values
                            data['macd'] = macd
                            data['signal'] = signal
                            
                            # Check if coin meets criteria
                            if (x_factor_threshold > data['x_factor'] and macd > signal):
                                updated_coins.append((symbol, data))
                
                except Exception as e:
                    self.log_activity(f"Error updating {symbol}: {str(e)}")
                    continue
            
            # Sort updated coins by X factor
            sorted_coins = sorted(updated_coins, key=lambda x: x[1]['x_factor'], reverse=True)
            new_top_coins = sorted_coins[:5]
            
            # Log changes in top coins
            self.log_activity("\n=== Top Coins After Interval Change ===")
            for rank, (symbol, data) in enumerate(new_top_coins, 1):
                self.log_activity(
                    f"{rank}. {symbol}: "
                    f"X Factor: {data['x_factor']:.2f}, "
                    f"DIF: {data['macd']:.8f}, "
                    f"DEA: {data['signal']:.8f}, "
                    f"Status: {'Above' if data['macd'] > data['signal'] else 'Below'}"
                )
            
            # Show changes in top coins
            added_coins = set(symbol for symbol, _ in new_top_coins) - previous_top_coins
            removed_coins = previous_top_coins - set(symbol for symbol, _ in new_top_coins)
            
            if added_coins:
                self.log_activity(f"\nNew coins in top 5: {', '.join(added_coins)}")
            if removed_coins:
                self.log_activity(f"\nRemoved from top 5: {', '.join(removed_coins)}")
            
            # Update trade table with new top coins
            self.update_trade_table()
            
            self.log_activity("Interval change process completed.")
            
        except Exception as e:
            self.log_activity(f"Error handling interval change: {str(e)}")
            messagebox.showerror("Error", f"Failed to update interval: {str(e)}")

    def check_internet_connectivity(self):
        """Check internet connectivity and stability"""
        try:
            self.client.ping()
            response = requests.get('https://www.google.com', timeout=5)
            return response.status_code == 200, True
        
        except requests.RequestException:
            return False

    def handle_connectivity_issue(self):
        """Handle internet connectivity issues"""
        try:
            self.log_activity("Internet connectivity issue detected")
            self.send_email(
                "CryptoBot Connectivity Issue",
                "Internet connectivity issue detected. Saving current state and stopping trading."
            )
            self.save_current_state()
            self.stop_trading()

            # Stop active trading but don't clear data
            # self.running = False
            # self.buying_enabled = False
            
            # Check for reconnection
            while not self.check_internet_connectivity():
                self.log_activity("Waiting for internet reconnection...")
                time.sleep(10)  # Wait for 10 seconds before checking again

            self.log_activity("Internet reconnected. Resuming operations.")
            self.send_email(
                "CryptoBot Reconnected",
                "Internet connection re-established. Resuming trading operations."
            )
            # Once connected, resume operations
            self.log_activity("\n=== Internet Connection Restored ===")
            self.resume_trading()
            
            # self.load_coin_allocations()
            # self.load_trade_data()
            # self.start_trading()
        except Exception as e:
            self.log_activity(f"Error handling connectivity: {str(e)}")


    def resume_trading(self):
        """Resume trading after connection is restored"""
        try:
            self.log_activity("Resuming trading operations...")
            
            # Load saved state
            if os.path.exists('active_trades.json'):
                with open('active_trades.json', 'r') as f:
                    saved_trades = json.load(f)
                    
                # Convert timestamps back to datetime objects
                for symbol, trade in saved_trades.items():
                    if 'entry_time' in trade:
                        trade['entry_time'] = datetime.strptime(
                            trade['entry_time'], 
                            '%Y-%m-%d %H:%M:%S'
                        )
                
                # Update active trades
                self.active_trades = saved_trades
                
            # Get fresh price data
            self.log_activity("Updating current prices...")
            tickers = self.client.get_ticker()
            for symbol in self.active_trades:
                try:
                    ticker = next((t for t in tickers if t['symbol'] == symbol), None)
                    if ticker:
                        current_price = float(ticker['lastPrice'])
                        self.active_trades[symbol]['current_price'] = current_price
                        self.log_activity(f"Updated {symbol} price: {current_price:.8f} USDT")
                except Exception as e:
                    self.log_activity(f"Error updating {symbol} price: {str(e)}")
            
            # Resume trading
            self.running = True
            if self.buying_enabled:
                self.buying_button.configure(text="Buying Enabled")
            
            # Update UI
            self.update_monitoring()
            self.update_active_trade_dropdown()
            self.update_trade_table()
            
            self.log_activity("Trading resumed successfully")
            self.buying_enabled = True
            
        except Exception as e:
            self.log_activity(f"Error resuming trading: {str(e)}")
            messagebox.showerror("Error", f"Failed to resume trading: {str(e)}")


    def on_trade_selected(self, event):
        """Handle trade selection from dropdown"""
        try:
            selected_trade = self.active_trade_var.get()
            if (selected_trade and selected_trade in self.active_trades):
                self.sell_button.configure(state=tk.NORMAL)  # Enable the sell button
                self.log_activity(f"Selected trade for selling: {selected_trade}")
            else:
                self.sell_button.configure(state=tk.NORMAL)  # Disable the sell button
                self.log_activity("No valid trade selected")
        except Exception as e:
            self.log_activity(f"Error handling trade selection: {str(e)}")

    def update_active_trade_dropdown(self):
        """Update the dropdown for active trades dynamically"""
        try:
            if hasattr(self, 'active_trade_dropdown'):
                # Preserve the currently selected trade
                current_selection = self.active_trade_var.get()
                
                # Update the dropdown values with the keys of active trades
                self.active_trade_dropdown['values'] = list(self.active_trades.keys())
                
                # Restore the previous selection if it is still valid
                if current_selection in self.active_trades:
                    self.active_trade_var.set(current_selection)
                    self.sell_button.configure(state=tk.NORMAL)  # Enable the sell button
                else:
                    self.active_trade_var.set('')  # Clear selection
                    self.sell_button.configure(state=tk.DISABLED)  # Disable the sell button
        except Exception as e:
            self.log_activity(f"Error updating active trade dropdown: {str(e)}")

    def sell_selected_trade(self):
        """Sell the selected active trade"""
        try:
            selected_trade = self.active_trade_var.get()
            if not selected_trade or selected_trade not in self.active_trades:
                messagebox.showwarning("Warning", "Please select a valid trade to sell")
                return

            # Get the current price of the selected trade
            current_price = None
            if selected_trade in self.coin_data:
                current_price = self.coin_data[selected_trade].get('current_price')

            if current_price is None:
                # Fetch the current price from Binance API if not available in coin_data
                tickers = self.client.get_ticker()
                ticker = next((t for t in tickers if t['symbol'] == selected_trade), None)
                if ticker:
                    current_price = float(ticker['lastPrice'])
                else:
                    messagebox.showerror("Error", f"Could not fetch current price for {selected_trade}")
                    return

            # Confirm the sell action
            response = messagebox.askyesno(
                "Confirm Sell",
                f"Are you sure you want to sell {selected_trade} at {current_price:.8f} USDT?"
            )
            if response:
                # Execute the sell operation
                self.sell_coin(selected_trade, current_price)

                # Remove the sold trade from the active_trades.json file
                if os.path.exists('active_trades.json'):
                    try:
                        with open('active_trades.json', 'r') as f:
                            active_trades = json.load(f)
                        if selected_trade in active_trades:
                            del active_trades[selected_trade]
                        with open('active_trades.json', 'w') as f:
                            json.dump(active_trades, f)
                        self.log_activity(f"Removed {selected_trade} from active_trades.json")
                    except Exception as e:
                        self.log_activity(f"Error removing {selected_trade} from active_trades.json: {str(e)}")

                self.active_trade_var.set('')  # Clear the selection
                self.update_active_trade_dropdown()  # Refresh the dropdown
                self.sell_button.configure(state=tk.DISABLED)
                self.log_activity(f"Successfully sold {selected_trade} at {current_price:.8f} USDT")
        except Exception as e:
            self.log_activity(f"Error selling selected trade: {str(e)}")
            messagebox.showerror("Error", f"Failed to sell selected trade: {str(e)}")

    def update_trading_parameters(self):
        """Update trading parameters and recalculate data"""
        try:
            # Validate parameters
            days = int(self.days_to_analyze.get())
            if days <= 0:
                raise ValueError("Days to analyze must be positive")
                
            x_factor = float(self.x_factor.get())
            if x_factor <= 0:
                raise ValueError("X factor must be positive")
                
            sell_lower_top = float(self.sell_lower_top.get())
            if sell_lower_top < 0:
                raise ValueError("Sell lower than top percentage cannot be negative")
                
            sell_lower_buy = float(self.sell_lower_buy.get())
            if sell_lower_buy < 0:
                raise ValueError("Sell lower than buy percentage cannot be negative")
            
            self.check_parameter_button = True

           
            # Log parameter update
            self.log_activity(
                f"\n=== Trading Parameters Updated ===\n"
                f"Days to Analyze: {days}\n"
                f"X Factor: {x_factor}\n"
                f"Sell Lower than Top: {sell_lower_top}%\n"
                f"Sell Lower than Buy: {sell_lower_buy}%"
            )
            
            messagebox.showinfo("Success", "Trading parameters updated successfully!")
            
        except ValueError as e:
            messagebox.showerror("Error", str(e))
        except Exception as e:
            error_msg = f"Error updating trading parameters: {str(e)}"
            self.log_activity(error_msg)
            messagebox.showerror("Error", error_msg)
    
    
    # Update the history table configuration and data insertion in the update_trade_history_table method:

    def update_trade_history_table(self):
        """Update the trade history table with all columns including highest price"""
        try:
            if hasattr(self, 'history_table'):
                # Clear existing items
                for item in self.history_table.get_children():
                    self.history_table.delete(item)

                # Configure columns for history table with new columns
                self.history_table["columns"] = (
                    "Date", "Symbol", "Buy Time", "Sell Time", "Duration",
                    "Buy Price", "Sell Price", "Highest Price", "High Time",
                    "USDT Value", "Profit/Loss"
                )
                
                # Configure column headings and widths
                self.history_table.column("Date", width=80, anchor='center')
                self.history_table.column("Symbol", width=80, anchor='center')
                self.history_table.column("Buy Time", width=100, anchor='center')
                self.history_table.column("Sell Time", width=100, anchor='center')
                self.history_table.column("Duration", width=80, anchor='center')
                self.history_table.column("Buy Price", width=100, anchor='e')
                self.history_table.column("Sell Price", width=100, anchor='e')
                self.history_table.column("Highest Price", width=100, anchor='e')
                self.history_table.column("High Time", width=100, anchor='center')
                self.history_table.column("USDT Value", width=100, anchor='e')
                self.history_table.column("Profit/Loss", width=100, anchor='e')
                
                # Set column headings
                self.history_table.heading("Date", text="Date")
                self.history_table.heading("Symbol", text="Symbol")
                self.history_table.heading("Buy Time", text="Buy Time")
                self.history_table.heading("Sell Time", text="Sell Time")
                self.history_table.heading("Duration", text="Duration")
                self.history_table.heading("Buy Price", text="Buy Price")
                self.history_table.heading("Sell Price", text="Sell Price")
                self.history_table.heading("Highest Price", text="Highest Price")
                self.history_table.heading("High Time", text="High Time")
                self.history_table.heading("USDT Value", text="USDT Value")
                self.history_table.heading("Profit/Loss", text="Profit/Loss")

                # Load and display trade history
                if os.path.exists('trade_history.json'):
                    with open('trade_history.json', 'r') as f:
                        trade_history = json.load(f)
                    
                    # Sort trades by sell time (most recent first)
                    trade_history.sort(
                        key=lambda x: datetime.strptime(x['sell_time'], '%Y-%m-%d %H:%M:%S'), 
                        reverse=True
                    )
                    
                    for trade in trade_history:
                        # Format date and times
                        trade_date = datetime.strptime(trade['sell_time'], '%Y-%m-%d %H:%M:%S').strftime('%Y-%m-%d')
                        buy_time = datetime.strptime(trade['buy_time'], '%Y-%m-%d %H:%M:%S').strftime('%H:%M:%S')
                        sell_time = datetime.strptime(trade['sell_time'], '%Y-%m-%d %H:%M:%S').strftime('%H:%M:%S')
                        
                        # Get highest price and time data (with fallback to "NIL" if not present)
                        highest_price = trade.get('highest_price', "NIL")
                        highest_price_time = trade.get('highest_price_time', "NIL")
                        if highest_price != "NIL":
                            highest_price = f"{float(highest_price):.8f}"
                        if highest_price_time != "NIL":
                            highest_price_time = datetime.strptime(highest_price_time, '%Y-%m-%d %H:%M:%S').strftime('%H:%M:%S')
                        
                        # Calculate USDT value
                        usdt_value = float(trade['quantity']) * float(trade['buy_price'])

                        # Insert trade data with new columns
                        item_id = self.history_table.insert('', 'end', values=(
                            trade_date,
                            trade['symbol'],
                            buy_time,
                            sell_time,
                            trade['duration'],
                            f"{float(trade['buy_price']):.8f}",
                            f"{float(trade['sell_price']):.8f}",
                            highest_price,
                            highest_price_time,
                            f"{usdt_value:.2f}",
                            f"{float(trade['profit']):+.2f}"
                        ))
                        
                        # Color code profit/loss
                        if float(trade['profit']) > 0:
                            self.history_table.tag_configure('profit', foreground='green')
                            self.history_table.item(item_id, tags=('profit',))
                        else:
                            self.history_table.tag_configure('loss', foreground='red')
                            self.history_table.item(item_id, tags=('loss',))

        except Exception as e:
            self.log_activity(f"Error updating trade history table: {str(e)}")
            print(f"Error updating trade history table: {str(e)}")
    



    def check_smtp_connection(self):
        """Test SMTP server connectivity with detailed diagnostics"""
        try:
            # First test internet
            self.log_activity("Testing internet connectivity...")
            requests.get('https://www.google.com', timeout=5)
            self.log_activity("Internet connection OK")
            
            # Test DNS resolution
            self.log_activity(f"Resolving {self.smtp_server}...")
            smtp_ip = socket.gethostbyname(self.smtp_server)
            self.log_activity(f"DNS resolution OK: {smtp_ip}")
            
            # Test port 2525
            try:
                self.log_activity("Testing port 2525...")
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(10)
                
                # Try to connect to port 2525
                result = sock.connect_ex((self.smtp_server, 465))
                if result == 0:
                    self.log_activity("Port 2525 is open")
                else:
                    error_msg = f"Port 2525 connection failed (error code: {result})"
                    self.log_activity(error_msg)
                    raise ConnectionError(error_msg)
            finally:
                sock.close()
                    
            return True
            
            
        except requests.RequestException as e:
            self.log_activity(f"Internet connectivity error: {str(e)}")
            return False
        except socket.gaierror as e:
            self.log_activity(f"DNS resolution error: {str(e)}")
            return False
            
        except Exception as e:
            self.log_activity(f"SMTP connection test failed: {str(e)}")
            return False

    def calculate_investment_amount(self, usdt_balance, allocation_percent, min_notional):
        """Calculate safe investment amount based on available USDT"""
        try:
            # Calculate maximum possible investment
            max_investment = usdt_balance * (allocation_percent / 100)
            
            # Ensure investment doesn't exceed available balance
            safe_investment = min(max_investment, usdt_balance * 0.99)  # Use 99% of balance max
            
            # Ensure investment meets minimum notional
            if safe_investment < min_notional:
                return None
                
            return safe_investment
            
        except Exception as e:
            self.log_activity(f"Error calculating investment: {str(e)}")
            return None
        
    def update_active_trades_prices(self):
        """Update current prices for active trades every 30 seconds"""
        try:
            if self.active_trades:
                # Get all tickers at once to minimize API calls
                tickers = self.client.get_ticker()
                
                for symbol in self.active_trades:
                    try:
                        # Find matching ticker
                        ticker = next((t for t in tickers if t['symbol'] == symbol), None)
                        if ticker:
                            current_price = float(ticker['lastPrice'])
                            
                            # Update price in coin_data
                            if symbol in self.coin_data:
                                self.coin_data[symbol]['current_price'] = current_price
                            
                            # Update price in active trades
                            self.active_trades[symbol]['current_price'] = current_price
                            
                            # Calculate profit/loss
                            trade = self.active_trades[symbol]
                            profit = (current_price - trade['buy_price']) * trade['quantity']
                            
                            # self.log_activity(
                            #     f"Updated {symbol} price: "
                            #     f"{current_price:.8f} USDT | "
                            #     f"P/L: {profit:+.2f} USDT"
                            # )
                            
                            self.update_active_trades_data()
                            self.update_trades()

                            # Update USDT in trade value
                            self.update_usdt_in_trade()  # Add this line
                            
                            # Update monitoring window if open
                            if hasattr(self, 'monitoring_window') and self.monitoring_window.winfo_exists():
                                self.update_monitoring()
                                
                    except Exception as e:
                        self.log_activity(f"Error updating price for {symbol}: {str(e)}")
                        continue
                        
            # Schedule next update in 30 seconds
            self.root.after(30000, self.update_active_trades_prices)
                
        except Exception as e:
            self.log_activity(f"Error in price update loop: {str(e)}")

    def test_network_connectivity(self):
        """Test network connectivity to Gmail SMTP servers"""
        try:
            self.log_activity("\n=== Testing Network Connectivity ===")
            
            # Test internet connection
            try:
                requests.get('https://www.google.com', timeout=5)
                self.log_activity("Internet connection: OK")
            except:
                self.log_activity("No internet connection detected")
                return False
                
            # Test DNS resolution
            try:
                smtp_ip = socket.gethostbyname('smtp.gmail.com')
                self.log_activity(f"DNS resolution: OK ({smtp_ip})")
            except:
                self.log_activity("DNS resolution failed")
                return False
                
            # Test SMTP ports
            ports = [587, 465]
            for port in ports:
                try:
                    with socket.create_connection(('smtp.gmail.com', port), timeout=5):
                        self.log_activity(f"Port {port}: Open")
                except:
                    self.log_activity(f"Port {port}: Blocked/Closed")
                    
            return True
            
        except Exception as e:
            self.log_activity(f"Network test failed: {str(e)}")
            return False



    def sell_coin(self, symbol, price):
        """Sell a coin and execute sell order on Binance with improved balance checking"""
        try:
            # Get trade data
            if symbol not in self.active_trades:
                self.log_activity(f"Cannot sell {symbol}: Not found in active trades")
                return
                
            trade = self.active_trades[symbol]
            desired_quantity = trade['quantity']

            # Get symbol info for precision before checking balance
            info = self.client.get_symbol_info(symbol)
            if not info:
                self.log_activity(f"Cannot sell {symbol}: Symbol info not found")
                return
                
            # Calculate quantity with proper rounding
            lot_size_filter = next(filter(lambda x: x['filterType'] == 'LOT_SIZE', info['filters']))
            step_size = float(lot_size_filter['stepSize'])
            precision = len(str(step_size).split('.')[-1].rstrip('0'))

            # Check actual asset balance before selling
            try:
                account = self.client.get_account()
                asset = symbol.replace('USDT', '')
                available_balance = float(next(
                    (asset_info['free'] for asset_info in account['balances'] 
                    if asset_info['asset'] == asset),
                    0
                ))
                
                self.log_activity(
                    f"\nChecking balance for {symbol}:\n"
                    f"Desired: {desired_quantity}\n"
                    f"Available: {available_balance}"
                )
                
                # Calculate the difference percentage
                balance_diff_percent = abs(desired_quantity - available_balance) / desired_quantity * 100
                
                # If difference is less than 1%, use available balance
                if balance_diff_percent <= 1.0:
                    quantity = round(available_balance - (available_balance % float(step_size)), precision)
                    self.log_activity(
                        f"Small balance difference detected ({balance_diff_percent:.2f}%), "
                        f"adjusting quantity from {desired_quantity} to {quantity}"
                    )
                elif available_balance < desired_quantity:
                    error_msg = (
                        f"Insufficient balance to sell {symbol}:\n"
                        f"Required: {desired_quantity}\n"
                        f"Available: {available_balance}\n"
                        f"Difference: {balance_diff_percent:.2f}%"
                    )
                    self.log_activity(error_msg)
                    messagebox.showerror("Error", error_msg)
                    return
                else:
                    quantity = round(desired_quantity - (desired_quantity % float(step_size)), precision)

                # Rest of the sell logic...
                # Execute sell order
                order = self.client.create_order(
                    symbol=symbol,
                    side='SELL',
                    type='MARKET',
                    quantity=quantity
                )
                
                
                # Process successful order
                filled_quantity = float(order['executedQty'])
                filled_price = float(order['cummulativeQuoteQty']) / filled_quantity
                total_value = filled_price * filled_quantity
                profit = (filled_price - trade['buy_price']) * filled_quantity

                # Update balances
                self.free_usdt.set(str(float(self.free_usdt.get()) + total_value))
                self.usdt_in_trade.set(str(float(self.usdt_in_trade.get()) - (trade['buy_price'] * trade['quantity'])))
                
                # Save trade history
                self.save_trade_history(symbol, trade['buy_price'], filled_price, filled_quantity, profit)
                
                # Remove from active trades
                del self.active_trades[symbol]
                
                # Remove from allocations
                for i in range(1, 5):
                    coin_key = f"coin{i}"
                    if self.coin_names[coin_key].get() + "USDT" == symbol:
                        self.coin_names[coin_key].set("")
                        self.coin_allocations[coin_key]
                        self.price_labels[coin_key].config(text="0.00000000 USDT")
                        self.usdt_values[coin_key].config(text="0.00 USDT")
                        break
                
                # Add to sold coins
                self.sold_coins.add(symbol)
                
                # Send notification
                sell_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                self.send_email(
                    f"CryptoBot Sell Order: {symbol}",
                    f"Sell order executed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}:\n"
                    f"Buy Price: {trade['buy_price']:.8f} USDT\n"
                    f"Highest Price: {trade.get('highest_price', trade['buy_price']):.8f} USDT\n"
                    f"Sell Price: {filled_price:.8f} USDT\n"
                    f"Quantity: {filled_quantity:.8f}\n"
                    f"Total Value: {total_value:.2f} USDT\n"
                    f"Profit/Loss: {profit:.2f} USDT\n"
                    f"Order ID: {order['orderId']}"
                )
                
                # Log success
                self.log_activity(
                    f"\nSold {symbol} successfully:\n"
                    f"Quantity: {filled_quantity:.8f}\n"
                    f"Price: {filled_price:.8f} USDT\n"
                    f"Total Value: {total_value:.2f} USDT\n"
                    f"Profit/Loss: {profit:.2f} USDT"
                )
                

                    # Remove from active trades file
                self.remove_active_trade(symbol)
            
                
                    # Update USDT in trade value
                self.update_usdt_in_trade()  # Add this line
                        
                
                # Update monitoring window's current trades section if it exists
                if hasattr(self, 'monitor_table') and self.monitor_table and \
                    self.monitoring_window and self.monitoring_window.winfo_exists():
                    # Remove existing entry for this symbol
                    for item in self.monitor_table.get_children():
                        if self.monitor_table.item(item)['values'][0] == symbol:
                            self.monitor_table.delete(item)
                            
                # Update UI
                self.update_monitoring()
                self.update_active_trade_dropdown()
                

                    

            except Exception as e:
                error_msg = f"Error checking balance for {symbol}: {str(e)}"
                self.log_activity(error_msg)
                raise
                
        except Exception as e:
            error_msg = f"Error selling {symbol}: {str(e)}"
            self.log_activity(error_msg)
            messagebox.showerror("Error", error_msg)


if __name__ == "__main__":
    root = tk.Tk()
    bot = CryptoBot(root)
    root.mainloop()



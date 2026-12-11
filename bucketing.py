def _update_bucketing_file_list(self):
    """Populate row-range entries with currently loaded Big Station files."""
    for widget in self.bucketing_file_frame.winfo_children():
        widget.destroy()
    self.bucketing_file_entries = {}

    # Get Big Station files (same criteria as Physics Model tab)
    big_files = []
    for idx, fpath in enumerate(self.file_paths_reverse):
        if self.file_is_big_station.get(fpath, False) and \
           self.bms_config.get(fpath, {}).get('enabled', False) and \
           self.bms_config.get(fpath, {}).get('bms_columns', []):
            big_files.append((self.file_check_labels[idx], idx))

    if not big_files:
        tk.Label(self.bucketing_file_frame,
                 text="⚠ No Big Station files available.\n"
                      "Open files in Reverse Polarization tab and enable BMS config first.",
                 bg='#1e1e1e', fg='orange', font=('Arial', 10),
                 justify='left').pack(pady=10, padx=10)
        return

    # Header
    header = tk.Frame(self.bucketing_file_frame, bg='#1e1e1e')
    header.pack(fill='x', pady=2)
    tk.Label(header, text="File", width=40, anchor='w', bg='#1e1e1e',
             fg='white', font=('Arial', 9, 'bold')).pack(side='left', padx=5)
    tk.Label(header, text="Start Row", width=12, bg='#1e1e1e',
             fg='white', font=('Arial', 9, 'bold')).pack(side='left', padx=5)
    tk.Label(header, text="End Row", width=12, bg='#1e1e1e',
             fg='white', font=('Arial', 9, 'bold')).pack(side='left', padx=5)
    tk.Label(header, text="Rows in File", width=12, bg='#1e1e1e',
             fg='white', font=('Arial', 9, 'bold')).pack(side='left', padx=5)

    for label, idx in big_files:
        row = tk.Frame(self.bucketing_file_frame, bg='#1e1e1e')
        row.pack(fill='x', pady=2)

        tk.Label(row, text=label, width=40, anchor='w', bg='#1e1e1e',
                 fg='white', font=('Arial', 9)).pack(side='left', padx=5)

        start_entry = tk.Entry(row, width=12, bg='#333333',
                                fg='white', insertbackground='white')
        start_entry.pack(side='left', padx=5)
        start_entry.insert(0, "0")

        end_entry = tk.Entry(row, width=12, bg='#333333',
                              fg='white', insertbackground='white')
        end_entry.pack(side='left', padx=5)

        # Default end = length of file
        try:
            n_rows = len(self.original_dfs[idx])
        except Exception:
            n_rows = 100
        end_entry.insert(0, str(n_rows))

        tk.Label(row, text=str(n_rows), width=12, bg='#1e1e1e',
                 fg='#4CAF50', font=('Arial', 9)).pack(side='left', padx=5)

        self.bucketing_file_entries[label] = (start_entry, end_entry, idx)

def _add_bin_row(self, default_name=None, default_min=None, default_max=None):
    """Add a new bin row to the bin configuration."""
    row = tk.Frame(self.bucketing_bin_frame, bg='#1e1e1e')
    row.pack(fill='x', pady=2)

    # Bin name
    tk.Label(row, text="Name:", bg='#1e1e1e', fg='white').pack(side='left', padx=2)
    name_entry = tk.Entry(row, width=12, bg='#333333', fg='white',
                           insertbackground='white')
    name_entry.pack(side='left', padx=2)
    name_entry.insert(0, default_name if default_name else f"Bin {len(self.bin_entries) + 1}")

    tk.Label(row, text="Min (mV):", bg='#1e1e1e', fg='white').pack(side='left', padx=2)
    min_entry = tk.Entry(row, width=8, bg='#333333', fg='white',
                          insertbackground='white')
    min_entry.pack(side='left', padx=2)
    if default_min is not None:
        min_entry.insert(0, str(default_min))

    tk.Label(row, text="Max (mV):", bg='#1e1e1e', fg='white').pack(side='left', padx=2)
    max_entry = tk.Entry(row, width=8, bg='#333333', fg='white',
                          insertbackground='white')
    max_entry.pack(side='left', padx=2)
    if default_max is not None:
        max_entry.insert(0, str(default_max))

    entry_dict = {
        'name_entry': name_entry,
        'min_entry': min_entry,
        'max_entry': max_entry,
        'row': row,
    }

    def _delete():
        row.destroy()
        if entry_dict in self.bin_entries:
            self.bin_entries.remove(entry_dict)

    delete_btn = ttk.Button(row, text="Delete", command=_delete)
    delete_btn.pack(side='left', padx=5)

    entry_dict['delete_btn'] = delete_btn
    self.bin_entries.append(entry_dict)

def _compute_bucketing(self):
    """Compute deviations and assign cells to bins."""
    if not self.bucketing_file_entries:
        messagebox.showerror("Error", "No files to process. Load Big Station files first.")
        return

    # ---- Parse bin configs ----
    bins = []
    for entry in self.bin_entries:
        try:
            name = entry['name_entry'].get().strip()
            min_v = float(entry['min_entry'].get())
            max_v = float(entry['max_entry'].get())
            if not name:
                raise ValueError("Bin name is empty")
            if min_v >= max_v:
                raise ValueError(f"Bin '{name}': Min must be < Max")
            bins.append({'name': name, 'min': min_v, 'max': max_v})
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid bin config: {e}")
            return

    if not bins:
        messagebox.showerror("Error", "At least one bin is required.")
        return

    # ---- Process each file ----
    results = []

    for label, (start_entry, end_entry, file_idx) in self.bucketing_file_entries.items():
        try:
            start_row = int(start_entry.get())
            end_row = int(end_entry.get())
        except ValueError:
            messagebox.showerror("Error", f"Invalid row range for '{label}'. Use integers.")
            return

        df = self.original_dfs[file_idx]
        n_rows = len(df)

        if start_row < 0 or end_row > n_rows or start_row >= end_row:
            messagebox.showerror(
                "Error",
                f"Invalid row range for '{label}': [{start_row}, {end_row}]. "
                f"File has {n_rows} rows.")
            return

        df_window = df.iloc[start_row:end_row]

        config = self.bms_config.get(self.file_paths_reverse[file_idx], {})
        bms_cols = config.get('bms_columns', [])
        cells_per = config.get('cells_per_channel', [])

        if not bms_cols:
            messagebox.showerror("Error", f"No BMS config for '{label}'.")
            return

        # ---- Average each channel over the window ----
        channel_avgs = []
        for col in bms_cols:
            if col in df_window.columns:
                try:
                    channel_avgs.append(float(pd.to_numeric(df_window[col], errors='coerce').mean()))
                except Exception:
                    channel_avgs.append(np.nan)
            else:
                channel_avgs.append(np.nan)

        # ---- Expand to individual cells ----
        cell_voltages = []
        for ch_avg, n_cells in zip(channel_avgs, cells_per):
            for _ in range(n_cells):
                cell_voltages.append(ch_avg)

        if not cell_voltages:
            continue

        # ---- Stack average ----
        stack_avg = np.nanmean(cell_voltages)

        # ---- Deviation & bin assignment ----
        for cell_num, voltage in enumerate(cell_voltages, start=1):
            if np.isnan(voltage):
                continue
            deviation_mV = (voltage - stack_avg) * 1000.0

            assigned = "Unassigned"
            for b in bins:
                if b['min'] <= deviation_mV <= b['max']:
                    assigned = b['name']
                    break

            results.append({
                'file': label,
                'cell_num': cell_num,
                'voltage': voltage,
                'deviation': deviation_mV,
                'bin': assigned,
            })

    if not results:
        messagebox.showwarning("Warning", "No cells processed. Check row ranges and BMS config.")
        return

    # ---- Store for export ----
    self.bucketing_results = results
    self.bucketing_bins = bins

    # ---- Populate table ----
    for item in self.bucketing_tree.get_children():
        self.bucketing_tree.delete(item)

    bin_index_map = {b['name']: i for i, b in enumerate(bins)}

    for r in results:
        tag = 'unassigned'
        if r['bin'] in bin_index_map:
            tag = f"bin_{bin_index_map[r['bin']] % 6}"

        self.bucketing_tree.insert("", "end", values=(
            r['file'],
            r['cell_num'],
            f"{r['voltage']:.4f}",
            f"{r['deviation']:+.2f}",
            r['bin'],
        ), tags=(tag,))

    # ---- Update summary ----
    bin_counts = {b['name']: 0 for b in bins}
    bin_counts['Unassigned'] = 0
    for r in results:
        bin_counts[r['bin']] = bin_counts.get(r['bin'], 0) + 1

    lines = []
    for b in bins:
        lines.append(f"{b['name']:>10s}  [{b['min']:+.0f}, {b['max']:+.0f}] mV  →  "
                     f"{bin_counts.get(b['name'], 0):>5d} cells")
    if bin_counts.get('Unassigned', 0) > 0:
        lines.append(f"{'Unassigned':>10s}  (outside all bins)          →  "
                     f"{bin_counts['Unassigned']:>5d} cells")
    lines.append("")
    lines.append(f"Total cells processed: {len(results)}")

    self.bucketing_summary_label.config(text="\n".join(lines))

    messagebox.showinfo("Success",
                        f"Bucketing complete.\n"
                        f"{len(results)} cells processed across "
                        f"{len(self.bucketing_file_entries)} files.")

def _export_bucketing(self):
    """Export bucketing results to Excel (matches existing format)."""
    if not hasattr(self, 'bucketing_results') or not self.bucketing_results:
        messagebox.showerror("Error", "No results to export. Click 'Compute Bucketing' first.")
        return

    file_path = filedialog.asksaveasfilename(
        defaultextension=".xlsx",
        filetypes=[("Excel files", "*.xlsx")],
        initialfile="cell_bucketing.xlsx"
    )
    if not file_path:
        return

    try:
        from openpyxl import Workbook
        from openpyxl.styles import PatternFill, Font, Alignment

        wb = Workbook()
        ws = wb.active
        ws.title = "Cell Bucketing"

        bins = self.bucketing_bins

        # ---- Row 1: Header for bin limits ----
        ws.cell(1, 1, "Bin Name").font = Font(bold=True)
        ws.cell(1, 2, "Min (mV)").font = Font(bold=True)
        ws.cell(1, 3, "Max (mV)").font = Font(bold=True)
        ws.cell(1, 4, "Count").font = Font(bold=True)

        bin_counts = {}
        for r in self.bucketing_results:
            bin_counts[r['bin']] = bin_counts.get(r['bin'], 0) + 1

        for i, b in enumerate(bins):
            ws.cell(2 + i, 1, b['name'])
            ws.cell(2 + i, 2, b['min'])
            ws.cell(2 + i, 3, b['max'])
            ws.cell(2 + i, 4, bin_counts.get(b['name'], 0))

        # If Unassigned exists, add a row
        if bin_counts.get('Unassigned', 0) > 0:
            r_idx = 2 + len(bins)
            ws.cell(r_idx, 1, "Unassigned")
            ws.cell(r_idx, 2, "-")
            ws.cell(r_idx, 3, "-")
            ws.cell(r_idx, 4, bin_counts['Unassigned'])

        # ---- Main table starts at row = len(bins) + 5 ----
        table_start = max(6, len(bins) + 5)
        headers = ["File", "Cell #", "Voltage (V)", "Deviation (mV)"] + [b['name'] for b in bins]
        for col_idx, h in enumerate(headers, start=1):
            cell = ws.cell(table_start, col_idx, h)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="4CAF50", end_color="4CAF50",
                                     fill_type="solid")
            cell.alignment = Alignment(horizontal='center')

        # Bin colors
        color_palette = ["C6EFCE", "FFEB9C", "BDD7EE", "FFCC99", "E1BEE7", "FFC7CE"]
        bin_colors = {}
        for i, b in enumerate(bins):
            bin_colors[b['name']] = color_palette[i % len(color_palette)]

        bin_col_index = {b['name']: 4 + i + 1 for i, b in enumerate(bins)}

        for row_offset, r in enumerate(self.bucketing_results, start=1):
            excel_row = table_start + row_offset
            ws.cell(excel_row, 1, r['file'])
            ws.cell(excel_row, 2, r['cell_num'])
            ws.cell(excel_row, 3, round(r['voltage'], 4))
            ws.cell(excel_row, 4, round(r['deviation'], 2))

            # Mark the assigned bin with a "1" and color it
            if r['bin'] in bin_col_index:
                col_idx = bin_col_index[r['bin']]
                ws.cell(excel_row, col_idx, 1)
                color = bin_colors[r['bin']]
                ws.cell(excel_row, col_idx).fill = PatternFill(
                    start_color=color, end_color=color, fill_type="solid"
                )

        wb.save(file_path)
        messagebox.showinfo("Success", f"Exported to:\n{file_path}")

    except Exception as e:
        messagebox.showerror("Export Error", str(e))
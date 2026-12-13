import calendar
from collections.abc import Callable
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
import sqlite3

import customtkinter as ctk

from ScrollableFrame import ScrollableFrame


def parse_payday_date(value: str) -> date:
    parsed_date = datetime.strptime(value, "%m-%d-%Y").date()
    if parsed_date.strftime("%m-%d-%Y") != value:
        raise ValueError("Payday date must use MM-DD-YYYY format.")
    return parsed_date


def format_payday_date(value: date) -> str:
    return value.strftime("%m-%d-%Y")


def scheduled_paydays(start_date: date, frequency: str, month_start: date) -> list[date]:
    month_start = month_start.replace(day=1)
    month_end = month_start + timedelta(days=calendar.monthrange(
        month_start.year, month_start.month
    )[1])

    if frequency == "monthly":
        if (month_start.year, month_start.month) < (start_date.year, start_date.month):
            return []
        day = min(
            start_date.day,
            calendar.monthrange(month_start.year, month_start.month)[1],
        )
        return [date(month_start.year, month_start.month, day)]

    interval = {"weekly": 7, "biweekly": 14}.get(frequency)
    if interval is None:
        raise ValueError(f"Unsupported paycheck frequency: {frequency}")

    days_until_month = (month_start - start_date).days
    intervals_until_month = max(0, (days_until_month + interval - 1) // interval)
    payday = start_date + timedelta(days=intervals_until_month * interval)
    paydays = []
    while payday < month_end:
        if payday >= month_start:
            paydays.append(payday)
        payday += timedelta(days=interval)
    return paydays


def create_paycheck_calendar_tab(
    tabview: ctk.CTkTabview,
    username: str,
    db_connection: sqlite3.Connection,
) -> Callable[[], None]:
    tab = tabview.add("Calendar")
    background = ("#EBEBEB", "#242424")
    card_color = ("#FFFFFF", "#343434")
    border_color = ("#B5B5B5", "#555555")
    text_color = ("#171717", "#FFFFFF")
    gray = ("#666666", "#B8B5BF")
    green = ("#228B22", "#00C853")
    red = ("#D32F2F", "#EF4444")
    today_color = ("#E8F0FE", "#26364A")
    frequencies = {
        "Weekly": "weekly",
        "Every 2 Weeks": "biweekly",
        "Monthly": "monthly",
    }

    db_connection.execute("""
        CREATE TABLE IF NOT EXISTS paycheck_schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,
            source_name TEXT NOT NULL,
            amount TEXT NOT NULL,
            start_date TEXT NOT NULL,
            frequency TEXT NOT NULL
                CHECK (frequency IN ('weekly', 'biweekly', 'monthly'))
        )
    """)
    db_connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_paycheck_schedules_username "
        "ON paycheck_schedules (username)"
    )
    db_connection.commit()

    content = ScrollableFrame(tab, fg_color=background)
    content.pack(fill="both", expand=True)
    ctk.CTkLabel(
        content, text="Paycheck Calendar", font=("Arial", 30, "bold")
    ).pack(anchor="w", padx=15, pady=(10, 5))
    ctk.CTkLabel(
        content,
        text="Predicted paydays only; forecasts are not added to your transactions.",
        font=("Arial", 16),
        text_color=gray,
    ).pack(anchor="w", padx=15, pady=(0, 15))

    summary = ctk.CTkFrame(content, fg_color=card_color)
    summary.pack(fill="x", padx=15, pady=(0, 12))
    ctk.CTkLabel(
        summary,
        text="Projected income this month",
        font=("Arial", 15),
        text_color=gray,
    ).pack(anchor="w", padx=18, pady=(14, 3))
    projected_income_label = ctk.CTkLabel(
        summary,
        text="$0.00",
        font=("Arial", 26, "bold"),
        text_color=green,
    )
    projected_income_label.pack(anchor="w", padx=18, pady=(3, 14))

    month_start = date.today().replace(day=1)
    navigation = ctk.CTkFrame(content, fg_color="transparent")
    navigation.pack(fill="x", padx=15, pady=(0, 5))
    ctk.CTkButton(
        navigation,
        text="Previous",
        width=90,
        command=lambda: change_month(-1),
    ).pack(side="left")
    month_label = ctk.CTkLabel(navigation, text="", font=("Arial", 20, "bold"))
    month_label.pack(side="left", expand=True)
    ctk.CTkButton(
        navigation,
        text="Next",
        width=90,
        command=lambda: change_month(1),
    ).pack(side="right")

    weekday_header = ctk.CTkFrame(content, fg_color="transparent")
    weekday_header.pack(fill="x", padx=15)
    for column, weekday in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")):
        weekday_header.grid_columnconfigure(column, weight=1, uniform="weekdays")
        ctk.CTkLabel(
            weekday_header, text=weekday, text_color=gray, font=("Arial", 12, "bold")
        ).grid(row=0, column=column, sticky="ew", padx=2, pady=4)

    calendar_container = ctk.CTkFrame(content, fg_color="transparent")
    calendar_container.pack(fill="x", padx=15, pady=(0, 16))

    ctk.CTkFrame(content, height=1, fg_color=border_color).pack(
        fill="x", padx=15, pady=12
    )
    ctk.CTkLabel(
        content, text="Paycheck Schedules", font=("Arial", 20, "bold")
    ).pack(anchor="w", padx=15, pady=(0, 8))

    schedules_list = ctk.CTkFrame(content, fg_color="transparent")
    schedules_list.pack(fill="x", padx=15, pady=(0, 12))

    form = ctk.CTkFrame(
        content,
        fg_color=card_color,
        border_color=border_color,
        border_width=1,
        corner_radius=12,
    )
    form.pack(fill="x", padx=15, pady=(0, 15))
    ctk.CTkLabel(form, text="Add a Paycheck Schedule", font=("Arial", 18, "bold")).pack(
        anchor="w", padx=15, pady=(12, 4)
    )
    source_entry = ctk.CTkEntry(
        form, placeholder_text="Income source (e.g. Job)"
    )
    source_entry.pack(fill="x", padx=15, pady=4)
    amount_entry = ctk.CTkEntry(form, placeholder_text="Paycheck amount (e.g. 1920.00)")
    amount_entry.pack(fill="x", padx=15, pady=4)
    start_date_entry = ctk.CTkEntry(
        form, placeholder_text="First payday (MM-DD-YYYY)"
    )
    start_date_entry.pack(fill="x", padx=15, pady=4)
    frequency_menu = ctk.CTkOptionMenu(form, values=list(frequencies))
    frequency_menu.pack(fill="x", padx=15, pady=4)
    frequency_menu.set("Every 2 Weeks")

    status_label = ctk.CTkLabel(content, text="", text_color=gray)
    status_label.pack(pady=(0, 8))
    form_buttons = ctk.CTkFrame(form, fg_color="transparent")
    form_buttons.pack(pady=(6, 12))
    save_button = ctk.CTkButton(form_buttons, text="Add Schedule")
    save_button.pack(side="left", padx=4)
    cancel_button = ctk.CTkButton(
        form_buttons, text="Cancel", command=lambda: cancel_edit()
    )
    cancel_button.pack(side="left", padx=4)
    cancel_button.pack_forget()

    editing_schedule_id = None

    def get_schedules():
        return db_connection.execute("""
            SELECT id, source_name, amount, start_date, frequency
            FROM paycheck_schedules
            WHERE username = ?
            ORDER BY id
        """, (username,)).fetchall()

    def clear_form() -> None:
        nonlocal editing_schedule_id
        editing_schedule_id = None
        source_entry.delete(0, ctk.END)
        amount_entry.delete(0, ctk.END)
        start_date_entry.delete(0, ctk.END)
        frequency_menu.set("Every 2 Weeks")
        save_button.configure(text="Add Schedule")
        cancel_button.pack_forget()

    def cancel_edit() -> None:
        clear_form()
        status_label.configure(text="")

    def edit_schedule(schedule_id: int) -> None:
        nonlocal editing_schedule_id
        schedule = db_connection.execute(
            "SELECT source_name, amount, start_date, frequency "
            "FROM paycheck_schedules WHERE id = ? AND username = ?",
            (schedule_id, username),
        ).fetchone()
        if schedule is None:
            status_label.configure(
                text="Could not find that paycheck schedule.",
                text_color=red,
            )
            refresh_paycheck_calendar()
            return

        source, amount, start_date_text, frequency = schedule
        editing_schedule_id = schedule_id
        source_entry.delete(0, ctk.END)
        source_entry.insert(0, source)
        amount_entry.delete(0, ctk.END)
        amount_entry.insert(0, f"{Decimal(str(amount)):.2f}")
        start_date_entry.delete(0, ctk.END)
        start_date_entry.insert(
            0, format_payday_date(date.fromisoformat(start_date_text))
        )
        frequency_menu.set(
            next(label for label, value in frequencies.items() if value == frequency)
        )
        save_button.configure(text="Save Changes")
        cancel_button.pack(side="left", padx=4)
        status_label.configure(text="Update the schedule details, then save.", text_color=gray)

    def remove_schedule(schedule_id: int) -> None:
        try:
            cursor = db_connection.execute(
                "DELETE FROM paycheck_schedules WHERE id = ? AND username = ?",
                (schedule_id, username),
            )
            if cursor.rowcount != 1:
                db_connection.rollback()
                status_label.configure(
                    text="Could not find that paycheck schedule to remove.",
                    text_color=red,
                )
                return
            db_connection.commit()
        except sqlite3.Error as error:
            db_connection.rollback()
            status_label.configure(
                text=f"Could not remove paycheck schedule: {error}",
                text_color=red,
            )
            return

        if editing_schedule_id == schedule_id:
            clear_form()
        refresh_paycheck_calendar()
        status_label.configure(text="Schedule removed.", text_color=green)

    def render_schedules() -> None:
        for child in schedules_list.winfo_children():
            child.destroy()

        schedules = get_schedules()
        if not schedules:
            ctk.CTkLabel(
                schedules_list,
                text="No paycheck schedules yet. Add one below to see predictions.",
                text_color=gray,
            ).pack(anchor="w", padx=4, pady=8)
            return

        for schedule_id, source, amount, start_date_text, frequency in schedules:
            row = ctk.CTkFrame(
                schedules_list,
                fg_color=card_color,
                border_color=border_color,
                border_width=1,
                corner_radius=10,
            )
            row.pack(fill="x", pady=3)
            frequency_label = next(
                label for label, value in frequencies.items() if value == frequency
            )
            ctk.CTkLabel(
                row, text=source, font=("Arial", 15, "bold"), anchor="w"
            ).pack(side="left", padx=12, pady=10)
            ctk.CTkLabel(
                row,
                text=(
                    f"${Decimal(str(amount)):,.2f} | {frequency_label} | "
                    f"Starting {format_payday_date(date.fromisoformat(start_date_text))}"
                ),
                text_color=gray,
                anchor="w",
            ).pack(side="left", padx=8, pady=10, expand=True, fill="x")
            ctk.CTkButton(
                row,
                text="Edit",
                width=60,
                command=lambda selected_id=schedule_id: edit_schedule(selected_id),
            ).pack(side="right", padx=(4, 8), pady=6)
            ctk.CTkButton(
                row,
                text="Remove",
                width=75,
                fg_color="#C62828",
                hover_color="#B71C1C",
                command=lambda selected_id=schedule_id: remove_schedule(selected_id),
            ).pack(side="right", padx=4, pady=6)

    def render_calendar() -> None:
        for child in calendar_container.winfo_children():
            child.destroy()

        month_label.configure(text=month_start.strftime("%B %Y"))
        weeks = calendar.monthcalendar(month_start.year, month_start.month)
        month_grid = ctk.CTkFrame(calendar_container, fg_color="transparent")
        month_grid.pack(fill="x")
        for column in range(7):
            month_grid.grid_columnconfigure(column, weight=1, uniform="calendar")

        schedules = get_schedules()
        paydays_by_date: dict[date, list[tuple[str, Decimal]]] = {}
        for _, source, amount_text, start_text, frequency in schedules:
            amount = Decimal(str(amount_text))
            for payday in scheduled_paydays(
                date.fromisoformat(start_text), frequency, month_start
            ):
                paydays_by_date.setdefault(payday, []).append((source, amount))

        projected_total = sum(
            (
                amount
                for payday_items in paydays_by_date.values()
                for _, amount in payday_items
            ),
            Decimal("0.00"),
        )
        projected_income_label.configure(text=f"${projected_total:,.2f}")

        for row_index, week in enumerate(weeks):
            month_grid.grid_rowconfigure(row_index, weight=1)
            for column, day_number in enumerate(week):
                if day_number == 0:
                    ctk.CTkFrame(
                        month_grid, fg_color="transparent", height=92
                    ).grid(row=row_index, column=column, sticky="nsew", padx=2, pady=2)
                    continue

                current_day = date(month_start.year, month_start.month, day_number)
                day_frame = ctk.CTkFrame(
                    month_grid,
                    fg_color=today_color if current_day == date.today() else card_color,
                    border_color=border_color,
                    border_width=1,
                    corner_radius=8,
                    height=92,
                )
                day_frame.grid(
                    row=row_index, column=column, sticky="nsew", padx=2, pady=2
                )
                day_frame.pack_propagate(False)
                ctk.CTkLabel(
                    day_frame,
                    text=str(day_number),
                    font=("Arial", 12, "bold"),
                    text_color=text_color,
                ).pack(anchor="w", padx=6, pady=(4, 0))
                for source, amount in paydays_by_date.get(current_day, []):
                    ctk.CTkLabel(
                        day_frame,
                        text=f"{source}: +${amount:,.2f}",
                        font=("Arial", 10),
                        text_color=green,
                        anchor="w",
                        justify="left",
                        wraplength=120,
                    ).pack(anchor="w", padx=5, pady=(2, 0))

    def refresh_paycheck_calendar() -> None:
        render_calendar()
        render_schedules()

    def change_month(offset: int) -> None:
        nonlocal month_start
        month_index = month_start.year * 12 + month_start.month - 1 + offset
        month_start = date(month_index // 12, month_index % 12 + 1, 1)
        render_calendar()

    def save_schedule() -> None:
        nonlocal editing_schedule_id
        source = source_entry.get().strip()
        if not source:
            status_label.configure(text="Enter an income source.", text_color=red)
            return

        try:
            amount = Decimal(amount_entry.get().strip())
            rounded_amount = amount.quantize(Decimal("0.01"))
            if not amount.is_finite() or amount <= 0 or amount != rounded_amount:
                raise ValueError
        except (InvalidOperation, ValueError):
            status_label.configure(
                text="Enter a positive amount with up to two decimal places.",
                text_color=red,
            )
            return

        start_date_text = start_date_entry.get().strip()
        try:
            start_date = parse_payday_date(start_date_text)
        except ValueError:
            status_label.configure(
                text="Enter a valid payday date in MM-DD-YYYY format.",
                text_color=red,
            )
            return

        frequency = frequencies.get(frequency_menu.get())
        if frequency is None:
            status_label.configure(text="Choose a paycheck frequency.", text_color=red)
            return

        values = (source, str(rounded_amount), start_date.isoformat(), frequency)
        try:
            if editing_schedule_id is None:
                db_connection.execute(
                    "INSERT INTO paycheck_schedules "
                    "(source_name, amount, start_date, frequency, username) "
                    "VALUES (?, ?, ?, ?, ?)",
                    values + (username,),
                )
                success_message = "Paycheck schedule added."
            else:
                cursor = db_connection.execute(
                    "UPDATE paycheck_schedules SET source_name = ?, amount = ?, "
                    "start_date = ?, frequency = ? WHERE id = ? AND username = ?",
                    values + (editing_schedule_id, username),
                )
                if cursor.rowcount != 1:
                    db_connection.rollback()
                    status_label.configure(
                        text="Could not find that paycheck schedule to update.",
                        text_color=red,
                    )
                    return
                success_message = "Paycheck schedule updated."
            db_connection.commit()
        except sqlite3.Error as error:
            db_connection.rollback()
            status_label.configure(
                text=f"Could not save paycheck schedule: {error}",
                text_color=red,
            )
            return

        clear_form()
        refresh_paycheck_calendar()
        status_label.configure(text=success_message, text_color=green)

    save_button.configure(command=save_schedule)
    refresh_paycheck_calendar()
    return refresh_paycheck_calendar

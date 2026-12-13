import customtkinter as ctk
from tkinter import Canvas
from datetime import date, timedelta
from decimal import Decimal

from ScrollableFrame import ScrollableFrame


def create_reports_tab(tabview, username, db_connection):

    tab = tabview.add("Reports")

    background = ("#EBEBEB", "#242424")
    card_color = ("#FFFFFF", "#343434")
    green = ("#228B22", "#00C853")
    red = ("#D32F2F", "#EF4444")

    colors = [
        "#527DA7", "#57A88B", "#E5B35C",
        "#A18BC7", "#D98C83", "#78909C"
    ]

    selected_date = date.today()
    period = "Monthly"

    content = ScrollableFrame(
        tab, fg_color=background
    )
    content.pack(fill="both", expand=True)

    def money(amount):
        return f"${amount:,.2f}"

    def label(parent, text, size=14, bold=False, color=None):
        options = {}

        if color:
            options["text_color"] = color

        return ctk.CTkLabel(
            parent,
            text=text,
            font=("Arial", size, "bold" if bold else "normal"),
            **options
        )

    def card(parent):
        return ctk.CTkFrame(
            parent, fg_color=card_color, corner_radius=10
        )

    def date_range(day):
        if period == "Daily":
            return day, day + timedelta(days=1)

        if period == "Weekly":
            start = day - timedelta(days=day.weekday())
            return start, start + timedelta(days=7)

        start = day.replace(day=1)
        end = (start + timedelta(days=32)).replace(day=1)

        return start, end

    def get_totals(start, end):
        transactions = db_connection.execute("""
            SELECT kind, amount, category
            FROM transactions
            WHERE username = ?
            AND transaction_date >= ?
            AND transaction_date < ?
        """, (
            username, start.isoformat(), end.isoformat()
        )).fetchall()

        income = Decimal("0")
        expenses = Decimal("0")
        categories = {}

        for kind, amount, category in transactions:
            amount = Decimal(str(amount))

            if kind == "Expense":
                expenses += amount
                category = (category or "Other").strip().title()

                categories[category] = (
                    categories.get(category, Decimal("0")) + amount
                )
            else:
                income += amount

        return income, expenses, categories

    def change_period(choice):
        nonlocal period, selected_date

        period = choice
        selected_date = date.today()
        refresh()

    def move_date(direction):
        nonlocal selected_date

        start, end = date_range(selected_date)

        if direction < 0:
            selected_date = start - timedelta(days=1)
        else:
            selected_date = min(end, date.today())

        refresh()

    # Page title and report selection
    label(content, "Financial Reports", 26, True).pack(
        anchor="w", padx=15, pady=15
    )

    selector = ctk.CTkSegmentedButton(
        content,
        values=["Daily", "Weekly", "Monthly"],
        command=change_period
    )
    selector.set("Monthly")
    selector.pack(pady=5)

    navigation = ctk.CTkFrame(
        content, fg_color="transparent"
    )
    navigation.pack(pady=10)

    ctk.CTkButton(
        navigation, text="<", width=40,
        command=lambda: move_date(-1)
    ).pack(side="left", padx=10)

    date_label = label(navigation, "", 17, True)
    date_label.pack(side="left", padx=15)

    next_button = ctk.CTkButton(
        navigation, text=">", width=40,
        command=lambda: move_date(1)
    )
    next_button.pack(side="left", padx=10)

    report = ctk.CTkFrame(
        content, fg_color="transparent"
    )
    report.pack(fill="both", expand=True, padx=10)

    def refresh():

        for widget in report.winfo_children():
            widget.destroy()

        start, end = date_range(selected_date)

        if period == "Daily":
            heading = start.strftime("%B %d, %Y")

        elif period == "Weekly":
            heading = (
                start.strftime("%b %d, %Y") + " - " +
                (end - timedelta(days=1)).strftime("%b %d, %Y")
            )

        else:
            heading = start.strftime("%B %Y")

        date_label.configure(text=heading)

        next_button.configure(
            state="disabled" if end > date.today() else "normal"
        )

        income, expenses, categories = get_totals(start, end)
        remaining = income - expenses

        percentage = (
            f"{remaining / income * 100:.1f}%"
            if income > 0 else "N/A"
        )

        # Financial summary
        summary = ctk.CTkFrame(
            report, fg_color="transparent"
        )
        summary.pack(fill="x", pady=10)

        values = [
            ("Income", money(income), green),
            ("Expenses", money(expenses), red),
            ("Remaining", money(remaining),
             green if remaining >= 0 else red),
            ("Remaining %", percentage, None)
        ]

        for i, (title, value, color) in enumerate(values):

            summary.grid_columnconfigure(i, weight=1)

            box = card(summary)
            box.grid(row=0, column=i, sticky="nsew", padx=5)

            label(box, title).pack(pady=(15, 5))
            label(box, value, 20, True, color).pack(
                pady=(0, 15)
            )

        # Graph containers
        graphs = ctk.CTkFrame(
            report, fg_color="transparent"
        )
        graphs.pack(fill="x", pady=10)

        graphs.grid_columnconfigure(0, weight=1)
        graphs.grid_columnconfigure(1, weight=1)

        spending = card(graphs)
        spending.grid(
            row=0, column=0, sticky="nsew", padx=5
        )

        comparison = card(graphs)
        comparison.grid(
            row=0, column=1, sticky="nsew", padx=5
        )

        label(spending, "Spending by Category", 18, True).pack(
            pady=12
        )

        label(comparison, "Income vs. Expenses", 18, True).pack(
            pady=12
        )

        dark = ctk.get_appearance_mode() == "Dark"
        canvas_bg = card_color[1] if dark else card_color[0]
        canvas_text = "white" if dark else "#171717"

        # Spending donut chart
        pie = Canvas(
            spending, width=300, height=220,
            bg=canvas_bg, highlightthickness=0
        )
        pie.pack()

        if expenses > 0:

            angle = 90

            for i, (category, amount) in enumerate(categories.items()):

                extent = float(amount / expenses * 360)
                color = colors[i % len(colors)]

                if extent >= 359.99:
                    pie.create_oval(
                        55, 10, 245, 200,
                        fill=color, outline=""
                    )
                else:
                    pie.create_arc(
                        55, 10, 245, 200,
                        start=angle, extent=extent,
                        fill=color, outline=""
                    )

                angle += extent

                label(
                    spending,
                    f"{category}: {money(amount)} "
                    f"({amount / expenses * 100:.1f}%)",
                    13
                ).pack(anchor="w", padx=20, pady=3)

            pie.create_oval(
                100, 55, 200, 155,
                fill=canvas_bg, outline=""
            )

            pie.create_text(
                150, 98, text=money(expenses),
                fill=canvas_text,
                font=("Arial", 14, "bold")
            )

            pie.create_text(
                150, 118, text="Expenses",
                fill=canvas_text
            )

        else:
            pie.create_text(
                150, 105,
                text="No expenses for this period",
                fill=canvas_text
            )

        # Income and expense history
        history = []
        history_date = selected_date

        for i in range(4):

            first, last = date_range(history_date)
            earned, spent, _ = get_totals(first, last)

            name = (
                first.strftime("%b")
                if period == "Monthly"
                else first.strftime("%m/%d")
            )

            history.insert(0, (name, earned, spent))
            history_date = first - timedelta(days=1)

        bar = Canvas(
            comparison, width=300, height=240,
            bg=canvas_bg, highlightthickness=0
        )
        bar.pack()

        maximum = max(
            [max(row[1], row[2]) for row in history]
            + [Decimal("1")]
        )

        for i, (name, earned, spent) in enumerate(history):

            x = 25 + i * 68

            income_height = float(earned / maximum * 165)
            expense_height = float(spent / maximum * 165)

            bar.create_rectangle(
                x, 195 - income_height, x + 22, 195,
                fill="#57A88B", outline=""
            )

            bar.create_rectangle(
                x + 24, 195 - expense_height, x + 46, 195,
                fill="#D98C83", outline=""
            )

            bar.create_text(
                x + 23, 215, text=name,
                fill=canvas_text
            )

        label(comparison, "Income", color=green).pack()
        label(comparison, "Expenses", color=red).pack(
            pady=(0, 10)
        )

        # Budget performance
        budgets = card(report)
        budgets.pack(fill="x", padx=5, pady=10)

        month_start = selected_date.replace(day=1)
        month_end = (
            month_start + timedelta(days=32)
        ).replace(day=1)

        _, _, monthly_categories = get_totals(
            month_start, month_end
        )

        label(
            budgets,
            "Budget Performance - " + month_start.strftime("%B %Y"),
            18, True
        ).pack(anchor="w", padx=15, pady=12)

        saved_budgets = db_connection.execute("""
            SELECT category, budget_limit
            FROM dashboard_budgets
            WHERE username = ?
            ORDER BY category
        """, (username,)).fetchall()

        if not saved_budgets:
            label(budgets, "No budgets have been set.").pack(
                pady=10
            )

        for category, limit in saved_budgets:

            limit = Decimal(str(limit))

            spent = monthly_categories.get(
                category.strip().title(), Decimal("0")
            )

            progress = spent / limit if limit > 0 else 0
            color = red if spent > limit else green

            row = ctk.CTkFrame(
                budgets, fg_color="transparent"
            )
            row.pack(fill="x", padx=15, pady=8)

            label(row, category, 14, True).pack(anchor="w")

            label(
                row, f"{money(spent)} / {money(limit)}"
            ).pack(anchor="e")

            progress_bar = ctk.CTkProgressBar(
                row, progress_color=color
            )
            progress_bar.pack(fill="x", pady=5)
            progress_bar.set(min(float(progress), 1))

            if spent > limit:
                message = f"{money(spent - limit)} over budget"
            else:
                message = f"{money(limit - spent)} remaining"

            label(row, message, 13, color=color).pack(anchor="w")

        # Financial insights
        insights = card(report)
        insights.pack(fill="x", padx=5, pady=10)

        label(insights, "Financial Insights", 18, True).pack(
            anchor="w", padx=15, pady=12
        )

        if income == 0 and expenses == 0:
            message = "No financial activity for this period."

        elif remaining >= 0:
            message = f"You have {money(remaining)} remaining."

        else:
            message = (
                f"You spent {money(abs(remaining))} "
                "more than you earned."
            )

        label(
            insights, message,
            color=green if remaining >= 0 else red
        ).pack(anchor="w", padx=15, pady=5)

        if categories:

            largest = max(categories, key=categories.get)

            label(
                insights,
                f"Largest spending category: {largest} "
                f"({money(categories[largest])})"
            ).pack(anchor="w", padx=15, pady=5)

        previous_start, previous_end = date_range(
            start - timedelta(days=1)
        )

        _, previous_expenses, _ = get_totals(
            previous_start, previous_end
        )

        if previous_expenses > 0:

            change = (
                (expenses - previous_expenses)
                / previous_expenses * 100
            )

            direction = "increased" if change > 0 else "decreased"

            if change == 0:
                message = "Spending is unchanged."
            else:
                message = (
                    f"Spending {direction} by {abs(change):.1f}% "
                    "compared to the previous period."
                )

            label(
                insights, message,
                color=red if change > 0 else green
            ).pack(anchor="w", padx=15, pady=5)

    refresh()
    return refresh
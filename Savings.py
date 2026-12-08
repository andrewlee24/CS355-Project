import customtkinter as ctk


def create_savings_tab(tabview: ctk.CTkTabview) -> ctk.CTkFrame:
    return tabview.add("Savings")

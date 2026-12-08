import customtkinter as ctk


def create_bills_tab(tabview: ctk.CTkTabview) -> ctk.CTkFrame:
    return tabview.add("Bills")
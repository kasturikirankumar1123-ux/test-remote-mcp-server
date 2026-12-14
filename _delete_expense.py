from main import delete_expenses, List_out_expenses

print("BEFORE", List_out_expenses())
print("DELETE", delete_expenses(2, 800.0))
print("AFTER", List_out_expenses())

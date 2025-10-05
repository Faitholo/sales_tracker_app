import argparse
import csv
import os
import sys
from datetime import datetime
from typing import List, Dict, Optional


class SalesTracker:
    """Main class for handling sales tracking operations."""
    
    def __init__(self):
        self.sales_file = 'sales.csv'
        self.update_requests_file = 'update_sales.csv'
        self.csv_headers = ['ID', 'Item Name', 'Unit Cost', 'Quantity', 'Total', 'Date', 'Time']
        
    def validate_date(self, date_str: str) -> bool:
        """Validate date format YYYY-MM-DD."""
        try:
            if len(date_str) != 10:
                return False
            datetime.strptime(date_str, '%Y-%m-%d')
            parts = date_str.split('-')
            if len(parts) != 3 or len(parts[0]) != 4 or len(parts[1]) != 2 or len(parts[2]) != 2:
                return False
            return True
        except ValueError:
            return False
    
    def validate_time(self, time_str: str) -> bool:
        """Validate time format HH:MM (24 hour clock)."""
        try:
            if len(time_str) != 5:
                return False
            time_obj = datetime.strptime(time_str, '%H:%M')
            parts = time_str.split(':')
            if len(parts) != 2 or len(parts[0]) != 2 or len(parts[1]) != 2:
                return False
            return 0 <= time_obj.hour <= 23 and 0 <= time_obj.minute <= 59
        except ValueError:
            return False
    
    def validate_quantity(self, quantity_str: str) -> bool:
        """Validate quantity is a positive integer."""
        try:
            quantity = int(quantity_str)
            return quantity > 0
        except ValueError:
            return False
    
    def is_float_or_decimal(self, value_str: str) -> bool:
        """Check if value is a float or decimal."""
        try:
            float_val = float(value_str)
            int_val = int(float_val)
            return float_val != int_val
        except ValueError:
            return False
    
    def generate_id(self, item_name: str, date: str, time: str) -> str:
        """Generate ID by concatenating item_name, date, and time in lowercase without spaces/hyphens/colons."""
        clean_item_name = item_name.lower().replace(' ', '')
        clean_date = date.replace('-', '')
        clean_time = time.replace(':', '')
        return f"{clean_item_name}{clean_date}{clean_time}"
    
    def ensure_csv_exists(self, filename: str):
        """Create CSV file with headers if it doesn't exist."""
        if not os.path.exists(filename):
            with open(filename, 'w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow(self.csv_headers)
    
    def read_csv_data(self, filename: str) -> List[Dict]:
        """Read data from CSV file."""
        self.ensure_csv_exists(filename)
        data = []
        try:
            with open(filename, 'r', newline='', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    data.append(row)
        except Exception:
            pass
        return data
    
    def write_csv_row(self, filename: str, row_data: Dict):
        """Write a single row to CSV file."""
        self.ensure_csv_exists(filename)
        with open(filename, 'a', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=self.csv_headers)
            writer.writerow(row_data)
    
    def id_exists(self, record_id: str) -> bool:
        """Check if ID exists in sales.csv."""
        data = self.read_csv_data(self.sales_file)
        return any(row['ID'] == record_id for row in data)
    
    def create_entry(self, args):
        """Handle create command."""
        required_fields = ['item_name', 'unit_cost', 'quantity', 'total', 'date', 'time']
        missing_fields = []
        
        for field in required_fields:
            if not hasattr(args, field) or getattr(args, field) is None or getattr(args, field) == '':
                missing_fields.append(field)
        
        if missing_fields:
            print("ERROR: Provide all required fields. Use <item_name>, <unit_cost> <quantity> <total> <date> <time>.")
            return
        
        if self.is_float_or_decimal(args.quantity):
            print("ERROR: Quantity must be a non decimal number.")
            return
        
        if not self.validate_quantity(args.quantity):
            print("ERROR: Quantity must be a positive number.")
            return
        
        if not self.validate_date(args.date):
            print("ERROR: Date is not valid. Use the format YYYY-MM-DD.")
            return
        
        if not self.validate_time(args.time):
            print("ERROR: Time is not valid. Use the format HH:MM (24 hour clock).")
            return
        
        record_id = self.generate_id(args.item_name, args.date, args.time)
        
        row_data = {
            'ID': record_id,
            'Item Name': args.item_name,
            'Unit Cost': args.unit_cost,
            'Quantity': args.quantity,
            'Total': args.total,
            'Date': args.date,
            'Time': args.time
        }
        
        self.write_csv_row(self.sales_file, row_data)
        print("SUCCESS: Entry created!")
    
    def view_entries(self, args):
        """Handle view command."""
        data = self.read_csv_data(self.sales_file)
        
        data.reverse()
        
        filtered_data = data
        
        if hasattr(args, 'date') and args.date:
            filtered_data = [row for row in filtered_data if row['Date'] == args.date]
        
        if hasattr(args, 'item_name') and args.item_name:
            filtered_data = [row for row in filtered_data if row['Item Name'] == args.item_name]
        
        if filtered_data:
            print(f"{'ID':<30} {'Item Name':<20} {'Unit Cost':<10} {'Quantity':<10} {'Total':<10} {'Date':<12} {'Time':<8}")
            print("-" * 100)
            
            for row in filtered_data:
                print(f"{row['ID']:<30} {row['Item Name']:<20} {row['Unit Cost']:<10} {row['Quantity']:<10} {row['Total']:<10} {row['Date']:<12} {row['Time']:<8}")
    
    def request_update(self, args):
        """Handle request_update command."""
        if not hasattr(args, 'id') or not args.id or args.id == '':
            print("ERROR: Invalid ID provided")
            return
        
        if not self.id_exists(args.id):
            print("ERROR: Invalid ID provided")
            return
        
        if not hasattr(args, 'field') or not args.field or args.field == '' or \
           not hasattr(args, 'value') or not args.value or args.value == '':
            print("ERROR: Provide all required fields. Use <id> <item_name|unit_cost|quantity|total|date|time> <value>")
            return
        
        valid_fields = ['item_name', 'unit_cost', 'quantity', 'total', 'date', 'time']
        if args.field not in valid_fields:
            print("ERROR: Provide all required fields. Use <id> <item_name|unit_cost|quantity|total|date|time> <value>")
            return
        
        if args.field == 'quantity':
            if self.is_float_or_decimal(args.value):
                print("ERROR: Quantity must be a non decimal number.")
                return
            
            if not self.validate_quantity(args.value):
                print("ERROR: Quantity must be a positive number.")
                return
        
        if args.field == 'date':
            if not self.validate_date(args.value):
                print("ERROR: Date is not valid. Use the format YYYY-MM-DD.")
                return
        
        if args.field == 'time':
            if not self.validate_time(args.value):
                print("ERROR: Time is not valid. Use the format HH:MM (24 hour clock).")
                return
        
        sales_data = self.read_csv_data(self.sales_file)
        original_record = None
        for row in sales_data:
            if row['ID'] == args.id:
                original_record = row
                break
        
        if not original_record:
            print("ERROR: Invalid ID provided")
            return
        
        row_data = {
            'ID': original_record['ID'],
            'Item Name': original_record['Item Name'],
            'Unit Cost': original_record['Unit Cost'],
            'Quantity': original_record['Quantity'],
            'Total': original_record['Total'],
            'Date': original_record['Date'],
            'Time': original_record['Time']
        }
        
        field_mapping = {
            'item_name': 'Item Name',
            'unit_cost': 'Unit Cost',
            'quantity': 'Quantity',
            'total': 'Total',
            'date': 'Date',
            'time': 'Time'
        }
        
        if args.field in field_mapping:
            row_data[field_mapping[args.field]] = args.value
        
        self.write_csv_row(self.update_requests_file, row_data)
        print("SUCCESS: Update request created!")
    
    def view_update_requests(self, args):
        """Handle view_update_request command."""
        data = self.read_csv_data(self.update_requests_file)
        
        if data:
            print(f"{'ID':<30} {'Item Name':<20} {'Unit Cost':<10} {'Quantity':<10} {'Total':<10} {'Date':<12} {'Time':<8}")
            print("-" * 100)
            
            for row in data:
                print(f"{row['ID']:<30} {row['Item Name']:<20} {row['Unit Cost']:<10} {row['Quantity']:<10} {row['Total']:<10} {row['Date']:<12} {row['Time']:<8}")


def main():
    """Main function to handle command-line arguments."""
    parser = argparse.ArgumentParser(description='Sales Tracker CLI Application')
    parser.add_argument('--command', required=True, 
                       help='Command to execute: create, view, request_update, view_update_request')
    
    parser.add_argument('--item_name', help='Item name')
    parser.add_argument('--unit_cost', help='Unit cost')
    parser.add_argument('--quantity', help='Quantity')
    parser.add_argument('--total', help='Total')
    parser.add_argument('--date', help='Date in YYYY-MM-DD format')
    parser.add_argument('--time', help='Time in HH:MM format')
    
    parser.add_argument('--id', help='Record ID')
    parser.add_argument('--field', help='Field to update: item_name|unit_cost|quantity|total|date|time')
    parser.add_argument('--value', help='New value for the field')
    
    args = parser.parse_args()
    
    tracker = SalesTracker()
    
    if args.command == 'create':
        tracker.create_entry(args)
    elif args.command == 'view':
        tracker.view_entries(args)
    elif args.command == 'request_update':
        tracker.request_update(args)
    elif args.command == 'view_update_request':
        tracker.view_update_requests(args)
    else:
        print("ERROR: Invalid command provided. Use <create>, <view>, <request_update>, or <view_update_request>.")


if __name__ == '__main__':
    main()
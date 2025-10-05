import pytest
import os
import csv
import sys
from unittest.mock import patch, mock_open
from io import StringIO
import tempfile
import shutil

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import SalesTracker, main


class TestSalesTracker:
    """Test class for SalesTracker functionality."""
    
    @pytest.fixture
    def tracker(self):
        """Create a SalesTracker instance with temporary files."""
        tracker = SalesTracker()
        temp_dir = tempfile.mkdtemp()
        tracker.sales_file = os.path.join(temp_dir, 'test_sales.csv')
        tracker.update_requests_file = os.path.join(temp_dir, 'test_update_sales.csv')
        
        yield tracker
        
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def sample_sales_data(self, tracker):
        """Create sample data in sales CSV for testing."""
        tracker.ensure_csv_exists(tracker.sales_file)
        sample_data = [
            {'ID': 'apple202501011200', 'Item Name': 'Apple', 'Unit Cost': '1.50', 'Quantity': '10', 'Total': '15.00', 'Date': '2025-01-01', 'Time': '12:00'},
            {'ID': 'banana202501021330', 'Item Name': 'Banana', 'Unit Cost': '0.75', 'Quantity': '20', 'Total': '15.00', 'Date': '2025-01-02', 'Time': '13:30'},
            {'ID': 'apple202501031400', 'Item Name': 'Apple', 'Unit Cost': '1.60', 'Quantity': '5', 'Total': '8.00', 'Date': '2025-01-03', 'Time': '14:00'}
        ]
        
        with open(tracker.sales_file, 'a', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=tracker.csv_headers)
            for row in sample_data:
                writer.writerow(row)
        
        return sample_data

    def test_validate_date_valid(self, tracker):
        """Test valid date formats."""
        assert tracker.validate_date('2025-01-01') is True
        assert tracker.validate_date('2024-12-31') is True
        assert tracker.validate_date('2025-02-29') is False
        assert tracker.validate_date('2024-02-29') is True

    def test_validate_date_invalid(self, tracker):
        """Test invalid date formats."""
        assert tracker.validate_date('2025/01/01') is False
        assert tracker.validate_date('01-01-2025') is False
        assert tracker.validate_date('2025-1-1') is False
        assert tracker.validate_date('2025-13-01') is False
        assert tracker.validate_date('2025-01-32') is False
        assert tracker.validate_date('invalid') is False
        assert tracker.validate_date('') is False

    def test_validate_time_valid(self, tracker):
        """Test valid time formats."""
        assert tracker.validate_time('00:00') is True
        assert tracker.validate_time('12:30') is True
        assert tracker.validate_time('23:59') is True
        assert tracker.validate_time('01:15') is True

    def test_validate_time_invalid(self, tracker):
        """Test invalid time formats."""
        assert tracker.validate_time('24:00') is False
        assert tracker.validate_time('12:60') is False
        assert tracker.validate_time('1:30') is False
        assert tracker.validate_time('12:3') is False
        assert tracker.validate_time('12.30') is False
        assert tracker.validate_time('invalid') is False
        assert tracker.validate_time('') is False

    def test_validate_quantity_valid(self, tracker):
        """Test valid quantity values."""
        assert tracker.validate_quantity('1') is True
        assert tracker.validate_quantity('100') is True
        assert tracker.validate_quantity('999') is True

    def test_validate_quantity_invalid(self, tracker):
        """Test invalid quantity values."""
        assert tracker.validate_quantity('0') is False
        assert tracker.validate_quantity('-1') is False
        assert tracker.validate_quantity('1.5') is False
        assert tracker.validate_quantity('abc') is False
        assert tracker.validate_quantity('') is False

    def test_is_float_or_decimal(self, tracker):
        """Test float/decimal detection."""
        assert tracker.is_float_or_decimal('1.5') is True
        assert tracker.is_float_or_decimal('0.1') is True
        assert tracker.is_float_or_decimal('1') is False
        assert tracker.is_float_or_decimal('10') is False

    def test_generate_id(self, tracker):
        """Test ID generation."""
        result = tracker.generate_id('Apple', '2025-01-01', '12:00')
        assert result == 'apple202501011200'
        
        result = tracker.generate_id('Apple Juice', '2025-01-01', '12:00')
        assert result == 'applejuice202501011200'

    def test_ensure_csv_exists(self, tracker):
        """Test CSV file creation with headers."""
        assert not os.path.exists(tracker.sales_file)
        tracker.ensure_csv_exists(tracker.sales_file)
        assert os.path.exists(tracker.sales_file)
        
        with open(tracker.sales_file, 'r') as file:
            reader = csv.reader(file)
            headers = next(reader)
            assert headers == tracker.csv_headers

    def test_read_csv_data(self, tracker, sample_sales_data):
        """Test reading CSV data."""
        data = tracker.read_csv_data(tracker.sales_file)
        assert len(data) == 3
        assert data[0]['Item Name'] == 'Apple'
        assert data[1]['Item Name'] == 'Banana'

    def test_write_csv_row(self, tracker):
        """Test writing a row to CSV."""
        row_data = {
            'ID': 'test202501011200',
            'Item Name': 'Test Item',
            'Unit Cost': '5.00',
            'Quantity': '2',
            'Total': '10.00',
            'Date': '2025-01-01',
            'Time': '12:00'
        }
        
        tracker.write_csv_row(tracker.sales_file, row_data)
        data = tracker.read_csv_data(tracker.sales_file)
        assert len(data) == 1
        assert data[0]['Item Name'] == 'Test Item'

    def test_id_exists(self, tracker, sample_sales_data):
        """Test ID existence check."""
        assert tracker.id_exists('apple202501011200') is True
        assert tracker.id_exists('NonExistent') is False


class TestCreateCommand:
    """Test cases for create command."""
    
    @pytest.fixture
    def tracker(self):
        """Create a SalesTracker instance with temporary files."""
        tracker = SalesTracker()
        temp_dir = tempfile.mkdtemp()
        tracker.sales_file = os.path.join(temp_dir, 'test_sales.csv')
        tracker.update_requests_file = os.path.join(temp_dir, 'test_update_sales.csv')
        
        yield tracker
        
        shutil.rmtree(temp_dir)

    def test_create_success(self, tracker, capsys):
        """Test successful entry creation."""
        class MockArgs:
            item_name = 'Apple'
            unit_cost = '1.50'
            quantity = '10'
            total = '15.00'
            date = '2025-01-01'
            time = '12:00'
        
        tracker.create_entry(MockArgs())
        captured = capsys.readouterr()
        assert "SUCCESS: Entry created!" in captured.out
        
        data = tracker.read_csv_data(tracker.sales_file)
        assert len(data) == 1
        assert data[0]['Item Name'] == 'Apple'
        assert data[0]['ID'] == 'apple202501011200'

    def test_create_missing_fields(self, tracker, capsys):
        """Test create with missing required fields."""
        class MockArgs:
            item_name = None
            unit_cost = '1.50'
            quantity = '10'
            total = '15.00'
            date = '2025-01-01'
            time = '12:00'
        
        tracker.create_entry(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Provide all required fields. Use <item_name>, <unit_cost> <quantity> <total> <date> <time>." in captured.out

    def test_create_empty_fields(self, tracker, capsys):
        """Test create with empty fields."""
        class MockArgs:
            item_name = ''
            unit_cost = '1.50'
            quantity = '10'
            total = '15.00'
            date = '2025-01-01'
            time = '12:00'
        
        tracker.create_entry(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Provide all required fields. Use <item_name>, <unit_cost> <quantity> <total> <date> <time>." in captured.out

    def test_create_quantity_decimal(self, tracker, capsys):
        """Test create with decimal quantity."""
        class MockArgs:
            item_name = 'Apple'
            unit_cost = '1.50'
            quantity = '10.5'
            total = '15.00'
            date = '2025-01-01'
            time = '12:00'
        
        tracker.create_entry(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Quantity must be a non decimal number." in captured.out

    def test_create_quantity_negative(self, tracker, capsys):
        """Test create with negative quantity."""
        class MockArgs:
            item_name = 'Apple'
            unit_cost = '1.50'
            quantity = '-5'
            total = '15.00'
            date = '2025-01-01'
            time = '12:00'
        
        tracker.create_entry(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Quantity must be a positive number." in captured.out

    def test_create_quantity_zero(self, tracker, capsys):
        """Test create with zero quantity."""
        class MockArgs:
            item_name = 'Apple'
            unit_cost = '1.50'
            quantity = '0'
            total = '15.00'
            date = '2025-01-01'
            time = '12:00'
        
        tracker.create_entry(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Quantity must be a positive number." in captured.out

    def test_create_quantity_non_numeric(self, tracker, capsys):
        """Test create with non-numeric quantity."""
        class MockArgs:
            item_name = 'Apple'
            unit_cost = '1.50'
            quantity = 'abc'
            total = '15.00'
            date = '2025-01-01'
            time = '12:00'
        
        tracker.create_entry(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Quantity must be a positive number." in captured.out

    def test_create_invalid_date(self, tracker, capsys):
        """Test create with invalid date."""
        class MockArgs:
            item_name = 'Apple'
            unit_cost = '1.50'
            quantity = '10'
            total = '15.00'
            date = '2025/01/01'
            time = '12:00'
        
        tracker.create_entry(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Date is not valid. Use the format YYYY-MM-DD." in captured.out

    def test_create_invalid_time(self, tracker, capsys):
        """Test create with invalid time."""
        class MockArgs:
            item_name = 'Apple'
            unit_cost = '1.50'
            quantity = '10'
            total = '15.00'
            date = '2025-01-01'
            time = '25:00'
        
        tracker.create_entry(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Time is not valid. Use the format HH:MM (24 hour clock)." in captured.out


class TestViewCommand:
    """Test cases for view command."""
    
    @pytest.fixture
    def tracker_with_data(self):
        """Create tracker with sample data."""
        tracker = SalesTracker()
        temp_dir = tempfile.mkdtemp()
        tracker.sales_file = os.path.join(temp_dir, 'test_sales.csv')
        tracker.update_requests_file = os.path.join(temp_dir, 'test_update_sales.csv')
        
        tracker.ensure_csv_exists(tracker.sales_file)
        sample_data = [
            {'ID': 'apple202501011200', 'Item Name': 'Apple', 'Unit Cost': '1.50', 'Quantity': '10', 'Total': '15.00', 'Date': '2025-01-01', 'Time': '12:00'},
            {'ID': 'banana202501021330', 'Item Name': 'Banana', 'Unit Cost': '0.75', 'Quantity': '20', 'Total': '15.00', 'Date': '2025-01-02', 'Time': '13:30'},
            {'ID': 'apple202501031400', 'Item Name': 'Apple', 'Unit Cost': '1.60', 'Quantity': '5', 'Total': '8.00', 'Date': '2025-01-03', 'Time': '14:00'}
        ]
        
        with open(tracker.sales_file, 'a', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=tracker.csv_headers)
            for row in sample_data:
                writer.writerow(row)
        
        yield tracker
        
        shutil.rmtree(temp_dir)

    def test_view_all(self, tracker_with_data, capsys):
        """Test viewing all entries."""
        class MockArgs:
            date = None
            item_name = None
        
        tracker_with_data.view_entries(MockArgs())
        captured = capsys.readouterr()
        assert "apple202501031400" in captured.out
        assert "apple202501011200" in captured.out
        
        output = captured.out
        pos_recent = output.find("apple202501031400")
        pos_older = output.find("apple202501011200")
        assert pos_recent < pos_older, "Most recent entry should appear first in output"

    def test_view_by_date(self, tracker_with_data, capsys):
        """Test viewing entries by date."""
        class MockArgs:
            date = '2025-01-01'
            item_name = None
        
        tracker_with_data.view_entries(MockArgs())
        captured = capsys.readouterr()
        assert "apple202501011200" in captured.out
        assert "banana202501021330" not in captured.out

    def test_view_by_item_name(self, tracker_with_data, capsys):
        """Test viewing entries by item name."""
        class MockArgs:
            date = None
            item_name = 'Apple'
        
        tracker_with_data.view_entries(MockArgs())
        captured = capsys.readouterr()
        assert "apple202501031400" in captured.out
        assert "apple202501011200" in captured.out
        assert "banana202501021330" not in captured.out
        
        output = captured.out
        pos_recent = output.find("apple202501031400")
        pos_older = output.find("apple202501011200")
        assert pos_recent < pos_older, "Most recent entry should appear first in filtered output"

    def test_view_empty_results(self, tracker_with_data, capsys):
        """Test viewing with no matching results."""
        class MockArgs:
            date = '2025-12-31'
            item_name = None
        
        tracker_with_data.view_entries(MockArgs())
        captured = capsys.readouterr()
        assert "Apple" not in captured.out
        assert "Banana" not in captured.out


class TestRequestUpdateCommand:
    """Test cases for request_update command."""
    
    @pytest.fixture
    def tracker_with_data(self):
        """Create tracker with sample data."""
        tracker = SalesTracker()
        temp_dir = tempfile.mkdtemp()
        tracker.sales_file = os.path.join(temp_dir, 'test_sales.csv')
        tracker.update_requests_file = os.path.join(temp_dir, 'test_update_sales.csv')
        
        tracker.ensure_csv_exists(tracker.sales_file)
        sample_data = [
            {'ID': 'apple202501011200', 'Item Name': 'Apple', 'Unit Cost': '1.50', 'Quantity': '10', 'Total': '15.00', 'Date': '2025-01-01', 'Time': '12:00'}
        ]
        
        with open(tracker.sales_file, 'a', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=tracker.csv_headers)
            for row in sample_data:
                writer.writerow(row)
        
        yield tracker
        
        shutil.rmtree(temp_dir)

    def test_request_update_success(self, tracker_with_data, capsys):
        """Test successful update request."""
        class MockArgs:
            id = 'apple202501011200'
            field = 'quantity'
            value = '20'
        
        tracker_with_data.request_update(MockArgs())
        captured = capsys.readouterr()
        assert "SUCCESS: Update request created!" in captured.out

    def test_request_update_invalid_id_empty(self, tracker_with_data, capsys):
        """Test update request with empty ID."""
        class MockArgs:
            id = ''
            field = 'quantity'
            value = '20'
        
        tracker_with_data.request_update(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Invalid ID provided" in captured.out

    def test_request_update_invalid_id_missing(self, tracker_with_data, capsys):
        """Test update request with missing ID."""
        class MockArgs:
            id = None
            field = 'quantity'
            value = '20'
        
        tracker_with_data.request_update(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Invalid ID provided" in captured.out

    def test_request_update_invalid_id_nonexistent(self, tracker_with_data, capsys):
        """Test update request with non-existent ID."""
        class MockArgs:
            id = 'NonExistent'
            field = 'quantity'
            value = '20'
        
        tracker_with_data.request_update(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Invalid ID provided" in captured.out

    def test_request_update_missing_field(self, tracker_with_data, capsys):
        """Test update request with missing field."""
        class MockArgs:
            id = 'apple202501011200'
            field = None
            value = '20'
        
        tracker_with_data.request_update(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Provide all required fields. Use <id> <item_name|unit_cost|quantity|total|date|time> <value>" in captured.out

    def test_request_update_missing_value(self, tracker_with_data, capsys):
        """Test update request with missing value."""
        class MockArgs:
            id = 'apple202501011200'
            field = 'quantity'
            value = None
        
        tracker_with_data.request_update(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Provide all required fields. Use <id> <item_name|unit_cost|quantity|total|date|time> <value>" in captured.out

    def test_request_update_invalid_field(self, tracker_with_data, capsys):
        """Test update request with invalid field."""
        class MockArgs:
            id = 'apple202501011200'
            field = 'invalid_field'
            value = '20'
        
        tracker_with_data.request_update(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Provide all required fields. Use <id> <item_name|unit_cost|quantity|total|date|time> <value>" in captured.out

    def test_request_update_quantity_decimal(self, tracker_with_data, capsys):
        """Test update request with decimal quantity."""
        class MockArgs:
            id = 'apple202501011200'
            field = 'quantity'
            value = '10.5'
        
        tracker_with_data.request_update(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Quantity must be a non decimal number." in captured.out

    def test_request_update_quantity_negative(self, tracker_with_data, capsys):
        """Test update request with negative quantity."""
        class MockArgs:
            id = 'apple202501011200'
            field = 'quantity'
            value = '-5'
        
        tracker_with_data.request_update(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Quantity must be a positive number." in captured.out

    def test_request_update_invalid_date(self, tracker_with_data, capsys):
        """Test update request with invalid date."""
        class MockArgs:
            id = 'apple202501011200'
            field = 'date'
            value = '2025/01/01'
        
        tracker_with_data.request_update(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Date is not valid. Use the format YYYY-MM-DD." in captured.out

    def test_request_update_invalid_time(self, tracker_with_data, capsys):
        """Test update request with invalid time."""
        class MockArgs:
            id = 'apple202501011200'
            field = 'time'
            value = '25:00'
        
        tracker_with_data.request_update(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Time is not valid. Use the format HH:MM (24 hour clock)." in captured.out

    def test_request_update_quantity_non_numeric(self, tracker_with_data, capsys):
        """Test update request with non-numeric quantity."""
        class MockArgs:
            id = 'apple202501011200'
            field = 'quantity'
            value = 'abc'
        
        tracker_with_data.request_update(MockArgs())
        captured = capsys.readouterr()
        assert "ERROR: Quantity must be a positive number." in captured.out


class TestViewUpdateRequestCommand:
    """Test cases for view_update_request command."""
    
    @pytest.fixture
    def tracker_with_updates(self):
        """Create tracker with sales data and update requests using application methods."""
        tracker = SalesTracker()
        temp_dir = tempfile.mkdtemp()
        tracker.sales_file = os.path.join(temp_dir, 'test_sales.csv')
        tracker.update_requests_file = os.path.join(temp_dir, 'test_update_sales.csv')
        
        class MockSalesArgs1:
            item_name = 'Apple'
            unit_cost = '1.50'
            quantity = '10'
            total = '15.00'
            date = '2025-01-01'
            time = '12:00'
        
        class MockSalesArgs2:
            item_name = 'Banana'
            unit_cost = '0.75'
            quantity = '20'
            total = '15.00'
            date = '2025-01-02'
            time = '13:30'
        
        tracker.create_entry(MockSalesArgs1())
        tracker.create_entry(MockSalesArgs2())
        
        class MockUpdateArgs1:
            id = 'apple202501011200'
            field = 'quantity'
            value = '20'
        
        class MockUpdateArgs2:
            id = 'banana202501021330'
            field = 'unit_cost'
            value = '2.00'
        
        tracker.request_update(MockUpdateArgs1())
        tracker.request_update(MockUpdateArgs2())
        
        yield tracker
        
        shutil.rmtree(temp_dir)

    def test_view_update_requests(self, tracker_with_updates, capsys):
        """Test viewing update requests created through application methods."""
        class MockArgs:
            pass
        
        tracker_with_updates.view_update_requests(MockArgs())
        captured = capsys.readouterr()
        
        assert "apple202501011200" in captured.out
        assert "Apple" in captured.out
        assert "20" in captured.out 
        assert "1.50" in captured.out
        
        assert "banana202501021330" in captured.out
        assert "Banana" in captured.out 
        assert "2.00" in captured.out
        assert "20" in captured.out

    def test_view_update_requests_empty(self, capsys):
        """Test viewing update requests when none exist."""
        tracker = SalesTracker()
        temp_dir = tempfile.mkdtemp()
        tracker.update_requests_file = os.path.join(temp_dir, 'empty_update_sales.csv')
        
        class MockArgs:
            pass
        
        tracker.view_update_requests(MockArgs())
        captured = capsys.readouterr()
        
        shutil.rmtree(temp_dir)

    def test_update_request_roundtrip_consistency(self, capsys):
        """Test that data written by request_update can be read back by view_update_requests."""
        tracker = SalesTracker()
        temp_dir = tempfile.mkdtemp()
        tracker.sales_file = os.path.join(temp_dir, 'test_sales.csv')
        tracker.update_requests_file = os.path.join(temp_dir, 'test_update_sales.csv')
        
        try:
            class MockSalesArgs:
                item_name = 'Test Item'
                unit_cost = '5.00'
                quantity = '3'
                total = '15.00'
                date = '2025-01-15'
                time = '14:30'
            
            tracker.create_entry(MockSalesArgs())
            
            class MockUpdateArgs:
                id = 'testitem202501151430'
                field = 'quantity'
                value = '7'
            
            tracker.request_update(MockUpdateArgs())
            
            class MockViewArgs:
                pass
            
            tracker.view_update_requests(MockViewArgs())
            captured = capsys.readouterr()
            
            assert 'testitem202501151430' in captured.out
            assert 'Test Item' in captured.out
            assert '7' in captured.out
            assert '5.00' in captured.out 
            assert '15.00' in captured.out 
            assert '2025-01-15' in captured.out
            assert '14:30' in captured.out
            
        finally:
            shutil.rmtree(temp_dir)


class TestMainFunction:
    """Test cases for main CLI function."""
    
    def test_main_invalid_command(self, capsys):
        """Test main function with invalid command."""
        test_args = ['solution.py', '--command', 'invalid_command']
        
        with patch.object(sys, 'argv', test_args):
            main()
            captured = capsys.readouterr()
            assert "ERROR: Invalid command provided. Use <create>, <view>, <request_update>, or <view_update_request>." in captured.out

    @patch('tempfile.mkdtemp')
    def test_main_create_command(self, mock_mkdtemp, capsys):
        """Test main function with create command."""
        mock_mkdtemp.return_value = '/tmp/test'
        
        test_args = [
            'solution.py', 
            '--command', 'create',
            '--item_name', 'Apple',
            '--unit_cost', '1.50',
            '--quantity', '10',
            '--total', '15.00',
            '--date', '2025-01-01',
            '--time', '12:00'
        ]
        
        with patch.object(sys, 'argv', test_args), \
             patch('solution.SalesTracker') as mock_tracker_class:
            
            mock_tracker = mock_tracker_class.return_value
            main()
            mock_tracker.create_entry.assert_called_once()

    @patch('tempfile.mkdtemp')
    def test_main_view_command(self, mock_mkdtemp, capsys):
        """Test main function with view command."""
        mock_mkdtemp.return_value = '/tmp/test'
        
        test_args = [
            'solution.py', 
            '--command', 'view',
            '--date', '2025-01-01'
        ]
        
        with patch.object(sys, 'argv', test_args), \
             patch('solution.SalesTracker') as mock_tracker_class:
            
            mock_tracker = mock_tracker_class.return_value
            main()
            mock_tracker.view_entries.assert_called_once()

    @patch('tempfile.mkdtemp')
    def test_main_view_command_no_args(self, mock_mkdtemp, capsys):
        """Test main function with view command without any additional arguments."""
        mock_mkdtemp.return_value = '/tmp/test'
        
        test_args = [
            'solution.py', 
            '--command', 'view'
        ]
        
        with patch.object(sys, 'argv', test_args), \
             patch('solution.SalesTracker') as mock_tracker_class:
            
            mock_tracker = mock_tracker_class.return_value
            main()
            
            mock_tracker.view_entries.assert_called_once()
            
            call_args = mock_tracker.view_entries.call_args[0][0]
            assert not hasattr(call_args, 'date') or call_args.date is None
            assert not hasattr(call_args, 'item_name') or call_args.item_name is None

    def test_main_view_command_no_args_integration(self, capsys):
        """Test end-to-end view command without arguments using real application methods."""
        tracker = SalesTracker()
        temp_dir = tempfile.mkdtemp()
        tracker.sales_file = os.path.join(temp_dir, 'test_sales.csv')
        tracker.update_requests_file = os.path.join(temp_dir, 'test_update_sales.csv')
        
        try:
            class MockSalesArgs1:
                item_name = 'Apple'
                unit_cost = '1.50'
                quantity = '10'
                total = '15.00'
                date = '2025-01-01'
                time = '12:00'
            
            class MockSalesArgs2:
                item_name = 'Banana'
                unit_cost = '0.75'
                quantity = '20'
                total = '15.00'
                date = '2025-01-02'
                time = '13:30'
            
            tracker.create_entry(MockSalesArgs1())
            tracker.create_entry(MockSalesArgs2())
            
            test_args = [
                'solution.py',
                '--command', 'view'
            ]
            
            with patch.object(sys, 'argv', test_args), \
                 patch('solution.SalesTracker', return_value=tracker):
                
                main()
                captured = capsys.readouterr()
                
                assert 'apple202501011200' in captured.out
                assert 'banana202501021330' in captured.out
                assert 'Apple' in captured.out
                assert 'Banana' in captured.out
                
                pos_banana = captured.out.find('banana202501021330')
                pos_apple = captured.out.find('apple202501011200')
                assert pos_banana < pos_apple, "Most recent entry should appear first"
                
        finally:
            shutil.rmtree(temp_dir)

    @patch('tempfile.mkdtemp')
    def test_main_request_update_command(self, mock_mkdtemp, capsys):
        """Test main function with request_update command."""
        mock_mkdtemp.return_value = '/tmp/test'
        
        test_args = [
            'solution.py', 
            '--command', 'request_update',
            '--id', 'Apple2025-01-0112:00',
            '--field', 'quantity',
            '--value', '20'
        ]
        
        with patch.object(sys, 'argv', test_args), \
             patch('solution.SalesTracker') as mock_tracker_class:
            
            mock_tracker = mock_tracker_class.return_value
            main()
            mock_tracker.request_update.assert_called_once()

    @patch('tempfile.mkdtemp')
    def test_main_view_update_request_command(self, mock_mkdtemp, capsys):
        """Test main function with view_update_request command."""
        mock_mkdtemp.return_value = '/tmp/test'
        
        test_args = [
            'solution.py', 
            '--command', 'view_update_request'
        ]
        
        with patch.object(sys, 'argv', test_args), \
             patch('solution.SalesTracker') as mock_tracker_class:
            
            mock_tracker = mock_tracker_class.return_value
            main()
            mock_tracker.view_update_requests.assert_called_once()


class TestEdgeCases:
    """Test edge cases and boundary conditions."""
    
    @pytest.fixture
    def tracker(self):
        """Create a SalesTracker instance with temporary files."""
        tracker = SalesTracker()
        temp_dir = tempfile.mkdtemp()
        tracker.sales_file = os.path.join(temp_dir, 'test_sales.csv')
        tracker.update_requests_file = os.path.join(temp_dir, 'test_update_sales.csv')
        
        yield tracker
        
        shutil.rmtree(temp_dir)

    def test_create_with_special_characters(self, tracker, capsys):
        """Test create with special characters in item name."""
        class MockArgs:
            item_name = 'Cafe & Croissant'
            unit_cost = '5.50'
            quantity = '2'
            total = '11.00'
            date = '2025-01-01'
            time = '08:30'
        
        tracker.create_entry(MockArgs())
        captured = capsys.readouterr()
        assert "SUCCESS: Entry created!" in captured.out
        
        data = tracker.read_csv_data(tracker.sales_file)
        assert data[0]['Item Name'] == 'Cafe & Croissant'
        assert data[0]['ID'] == 'cafe&croissant202501010830'

    def test_leap_year_date_validation(self, tracker):
        """Test date validation for leap years."""
        assert tracker.validate_date('2024-02-29') is True
        assert tracker.validate_date('2025-02-29') is False 

    def test_boundary_time_values(self, tracker):
        """Test boundary time values."""
        assert tracker.validate_time('00:00') is True
        assert tracker.validate_time('23:59') is True
        assert tracker.validate_time('24:00') is False
        assert tracker.validate_time('23:60') is False

    def test_large_quantity_values(self, tracker, capsys):
        """Test with large quantity values."""
        class MockArgs:
            item_name = 'Bulk Item'
            unit_cost = '0.01'
            quantity = '999999'
            total = '9999.99'
            date = '2025-01-01'
            time = '12:00'
        
        tracker.create_entry(MockArgs())
        captured = capsys.readouterr()
        assert "SUCCESS: Entry created!" in captured.out

    def test_unicode_item_names(self, tracker, capsys):
        """Test with Unicode characters in item names."""
        class MockArgs:
            item_name = 'Apfel'
            unit_cost = '2.50'
            quantity = '5'
            total = '12.50'
            date = '2025-01-01'
            time = '15:30'
        
        tracker.create_entry(MockArgs())
        captured = capsys.readouterr()
        assert "SUCCESS: Entry created!" in captured.out
        
        data = tracker.read_csv_data(tracker.sales_file)
        assert data[0]['Item Name'] == 'Apfel'
        assert data[0]['ID'] == 'apfel202501011530'


if __name__ == '__main__':
    pytest.main(['-v', '--tb=short'])
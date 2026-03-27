#!/usr/bin/env python3
"""
Consolidates multiple order files for the same symbol into single orders.
Handles both numeric quantities and "ALL" special case.
"""

import json
import os
from pathlib import Path
import sys

ORDERS_DIR = Path("/home/sh0ter/.openclaw/workspace/daytrader/orders")

def load_order_files():
    """Load all JSON order files from the orders directory."""
    orders = []
    for file_path in ORDERS_DIR.glob("*.json"):
        try:
            with open(file_path, 'r') as f:
                order = json.load(f)
                order['_file_path'] = file_path
                orders.append(order)
        except Exception as e:
            print(f"Error loading {file_path}: {e}", file=sys.stderr)
    return orders

def consolidate_orders(orders):
    """
    Group orders by symbol and consolidate them.
    Returns a dict mapping symbol to consolidated order data.
    """
    consolidated = {}
    
    for order in orders:
        symbol = order['symbol']
        side = order['side']
        
        # Create key for grouping (symbol + side)
        key = f"{symbol}_{side}"
        
        if key not in consolidated:
            consolidated[key] = {
                'symbol': symbol,
                'side': side,
                'type': 'MARKET',  # Default to MARKET
                'quantity': 0,
                'has_all': False,
                'reasons': [],
                'order_ids': [],
                'file_paths': []
            }
        
        # Add order data to consolidated entry
        consolidated[key]['order_ids'].append(order['order_id'])
        consolidated[key]['reasons'].append(order['reason'])
        consolidated[key]['file_paths'].append(order['_file_path'])
        
        # Handle quantity (numeric or "ALL")
        quantity = order['quantity']
        if quantity == "ALL":
            consolidated[key]['has_all'] = True
        else:
            try:
                consolidated[key]['quantity'] += float(quantity)
            except ValueError:
                print(f"Warning: Invalid quantity '{quantity}' in order {order['order_id']}", file=sys.stderr)
    
    return consolidated

def create_consolidated_orders(consolidated_data):
    """Create consolidated order objects ready for JSON serialization."""
    consolidated_orders = {}
    
    for key, data in consolidated_data.items():
        symbol = data['symbol']
        side = data['side']
        
        # Generate new order ID
        order_num = len(consolidated_orders) + 1
        order_id = f"{side}_{symbol}_{order_num:03d}"
        
        # Determine final quantity
        if data['has_all']:
            final_quantity = "ALL"
        else:
            # Round to reasonable decimal places (max 8 for crypto)
            final_quantity = f"{data['quantity']:.8f}".rstrip('0').rstrip('.')
        
        # Create consolidated reason
        num_orders = len(data['order_ids'])
        if num_orders == 1:
            reason = data['reasons'][0]
        else:
            reason = f"Consolidated {num_orders} orders: " + "; ".join([
                f"{oid}: {r[:50]}{'...' if len(r) > 50 else ''}"
                for oid, r in zip(data['order_ids'], data['reasons'])
            ])
        
        # Create consolidated order
        consolidated_order = {
            "order_id": order_id,
            "symbol": symbol,
            "side": side,
            "type": "MARKET",
            "quantity": final_quantity,
            "reason": reason,
            "timestamp": "2026-03-22T16:23:00Z",  # Use current time
            "consolidated_from": data['order_ids']
        }
        
        consolidated_orders[order_id] = {
            'order': consolidated_order,
            'file_paths': data['file_paths']
        }
    
    return consolidated_orders

def save_consolidated_orders(consolidated_orders):
    """Save consolidated orders and delete original files."""
    saved_files = []
    deleted_files = []
    
    for order_id, data in consolidated_orders.items():
        # Save consolidated order
        file_path = ORDERS_DIR / f"{order_id}.json"
        try:
            with open(file_path, 'w') as f:
                json.dump(data['order'], f, indent=2)
            saved_files.append(str(file_path))
            print(f"Created consolidated order: {order_id}")
        except Exception as e:
            print(f"Error saving {file_path}: {e}", file=sys.stderr)
            continue
        
        # Delete original files
        for orig_file in data['file_paths']:
            try:
                os.remove(orig_file)
                deleted_files.append(str(orig_file))
                print(f"  Deleted: {os.path.basename(orig_file)}")
            except Exception as e:
                print(f"Error deleting {orig_file}: {e}", file=sys.stderr)
    
    return saved_files, deleted_files

def main():
    """Main execution function."""
    print("Loading order files...")
    orders = load_order_files()
    
    if not orders:
        print("No order files found.")
        return
    
    print(f"Found {len(orders)} order files.")
    
    print("\nConsolidating orders...")
    consolidated_data = consolidate_orders(orders)
    
    print(f"\nConsolidated into {len(consolidated_data)} groups:")
    for key, data in consolidated_data.items():
        symbol = data['symbol']
        side = data['side']
        count = len(data['order_ids'])
        quantity = "ALL" if data['has_all'] else f"{data['quantity']:.4f}"
        print(f"  {symbol} {side}: {count} orders → quantity: {quantity}")
    
    print("\nCreating consolidated orders...")
    consolidated_orders = create_consolidated_orders(consolidated_data)
    
    print("\nSaving consolidated orders and deleting originals...")
    saved_files, deleted_files = save_consolidated_orders(consolidated_orders)
    
    print(f"\nSummary:")
    print(f"  Created {len(saved_files)} consolidated order files")
    print(f"  Deleted {len(deleted_files)} original order files")
    print(f"\nConsolidated orders saved to: {ORDERS_DIR}")

if __name__ == "__main__":
    main()
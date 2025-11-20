"""
Root-level entry point for the Warehouse Inventory System.

This allows running either implementation from the repository root.
You can also run each implementation directly from its folder:
  - python selected/main.py
  - python unselected/main.py
"""

import argparse
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the Warehouse Inventory System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                    # Run 'selected' implementation (default)
  python main.py --impl selected     # Run 'selected' implementation
  python main.py --impl unselected   # Run 'unselected' implementation
  python selected/main.py            # Run directly from selected folder
  python unselected/main.py          # Run directly from unselected folder
        """.strip()
    )
    parser.add_argument(
        "--impl",
        choices=["selected", "unselected"],
        default="selected",
        help="Which implementation to run (default: selected)"
    )
    
    args = parser.parse_args()
    
    # Add the chosen implementation directory to the Python path
    impl_dir = Path(__file__).parent / args.impl
    if not impl_dir.exists():
        print(f"Error: Implementation folder '{args.impl}' not found at {impl_dir}")
        return 1
    
    sys.path.insert(0, str(impl_dir))
    
    # Import and run the App from the chosen implementation
    from presentation import App
    
    app = App()
    return app.run()


if __name__ == "__main__":
    raise SystemExit(main())


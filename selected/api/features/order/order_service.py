"""Order service with business logic - Approval Processing."""

from typing import List, Optional
from datetime import datetime

from .order_repository import OrderRepository
from .order_model import Order, OrderCreate, OrderStatusUpdate, OrderType, OrderStatus


class OrderService:
    """Service for order business logic - Approval Processing."""

    @staticmethod
    def get_orders(order_type: Optional[str] = None) -> List[Order]:
        """Get all orders."""
        return OrderRepository.get_all(order_type)

    @staticmethod
    def get_order_by_id(order_id: str) -> Optional[Order]:
        """Get order by ID."""
        return OrderRepository.get_by_id(order_id)

    @staticmethod
    def create_order(order_data: OrderCreate) -> Order:
        """Create a new order with validation."""
        # Business logic: Validate order data
        if not order_data.order_id:
            raise ValueError("Order ID is required")

        if not order_data.lines:
            raise ValueError("Order must have at least one line item")

        # Business logic: Validate line items and ensure products exist
        from api.features.product.product_repository import ProductRepository
        
        validated_lines = []
        for line in order_data.lines:
            quantity = line.get("quantity", 0)
            if quantity <= 0:
                raise ValueError("Line item quantity must be greater than 0")
            
            sku = line.get("sku", "")
            if not sku:
                raise ValueError("Line item SKU is required")
            
            # Business logic: Validate product exists
            product = ProductRepository.get_by_sku(sku)
            if not product:
                raise ValueError(f"Product with SKU '{sku}' not found")
            
            # Use product's current price if unit_price not provided or is 0
            unit_price = line.get("unit_price", 0)
            if not unit_price or unit_price == 0:
                unit_price = product.unit_price
            
            if unit_price < 0:
                raise ValueError("Line item unit price cannot be negative")
            
            validated_lines.append({
                "sku": sku,
                "quantity": quantity,
                "unit_price": unit_price,
            })

        # Convert to Order model
        placed_at = datetime.fromisoformat(order_data.placed_at) if order_data.placed_at else datetime.now()

        from .order_model import OrderLine, PaymentStatus

        order = Order(
            order_id=order_data.order_id,
            type=OrderType(order_data.type),
            status=OrderStatus(order_data.status),
            payment_status=PaymentStatus(order_data.payment_status),
            placed_at=placed_at,
            counterparty=order_data.counterparty,
            lines=[OrderLine(**line) for line in validated_lines],
        )

        return OrderRepository.create(order)

    @staticmethod
    def update_order_status(order_id: str, status_update: OrderStatusUpdate, approved_by: Optional[str] = None) -> Optional[Order]:
        """Update order status - Approval Processing."""
        # Business logic: Validate status transition
        existing = OrderRepository.get_by_id(order_id)
        if not existing:
            return None

        new_status = OrderStatus(status_update.status)
        from .order_model import PaymentStatus

        # Business logic: Approval workflow
        if new_status == OrderStatus.APPROVED:
            # Allow approval from any status (including fulfilled) - no status restriction
            # If approved_by is not provided, use a default value or make it optional
            if not approved_by:
                approved_by = "system"  # Default to "system" if not provided
            # Business logic: When order is approved, automatically set payment status to unpaid
            payment_status = PaymentStatus.UNPAID.value
            
            # Business logic: Restore inventory quantities when order is changed from fulfilled to approved
            # Only restore if order was previously fulfilled (to avoid double-restoration)
            if existing.status == OrderStatus.FULFILLED:
                OrderService._restore_inventory_for_order(existing)

        elif new_status == OrderStatus.REJECTED:
            if existing.status not in [OrderStatus.DRAFT, OrderStatus.PENDING]:
                raise ValueError(f"Cannot reject order in status: {existing.status.value}")
            payment_status = None
        elif new_status == OrderStatus.FULFILLED:
            # Business logic: When order is fulfilled, automatically set payment status to paid
            payment_status = PaymentStatus.PAID.value
            
            # Business logic: Deduct inventory quantities when order is fulfilled
            # Only deduct if order wasn't already fulfilled (to avoid double-deduction)
            if existing.status != OrderStatus.FULFILLED:
                OrderService._deduct_inventory_for_order(existing)
        else:
            payment_status = None

        # Update status (and payment status if needed)
        return OrderRepository.update_status(order_id, status_update.status, approved_by, payment_status)

    @staticmethod
    def approve_order(order_id: str, approved_by: str) -> Optional[Order]:
        """Approve an order - Approval Processing."""
        return OrderService.update_order_status(
            order_id,
            OrderStatusUpdate(status="approved"),
            approved_by=approved_by,
        )

    @staticmethod
    def reject_order(order_id: str, rejected_by: str) -> Optional[Order]:
        """Reject an order - Approval Processing."""
        return OrderService.update_order_status(
            order_id,
            OrderStatusUpdate(status="rejected"),
            approved_by=rejected_by,
        )

    @staticmethod
    def _deduct_inventory_for_order(order: Order) -> None:
        """Deduct inventory quantities for all products in an order when it's fulfilled."""
        from api.features.inventory.inventory_service import InventoryService
        from api.features.inventory.inventory_model import InventoryAdjustment
        from api.core.config import BusinessLogicConfig
        import logging

        LOG = logging.getLogger(__name__)
        inventory_service = InventoryService(BusinessLogicConfig.from_env())
        
        # Deduct inventory for each line item in the order
        for line in order.lines:
            try:
                adjustment = InventoryAdjustment(
                    sku=line.sku,
                    delta=-line.quantity,  # Negative delta to deduct from inventory
                    reason=f"Order {order.order_id} fulfilled",
                    performed_by="system",
                    performed_at=datetime.now(),
                )
                inventory_service.adjust_inventory(adjustment)
            except ValueError as e:
                # Log error but continue with other items
                # This handles cases where product doesn't exist or insufficient stock
                LOG.warning(f"Failed to deduct inventory for SKU {line.sku} in order {order.order_id}: {e}")
            except Exception as e:
                # Log unexpected errors
                LOG.error(f"Unexpected error deducting inventory for SKU {line.sku} in order {order.order_id}: {e}", exc_info=True)

    @staticmethod
    def _restore_inventory_for_order(order: Order) -> None:
        """Restore inventory quantities for all products in an order when it's changed from fulfilled to approved."""
        from api.features.inventory.inventory_service import InventoryService
        from api.features.inventory.inventory_model import InventoryAdjustment
        from api.core.config import BusinessLogicConfig
        import logging

        LOG = logging.getLogger(__name__)
        inventory_service = InventoryService(BusinessLogicConfig.from_env())
        
        # Restore inventory for each line item in the order
        for line in order.lines:
            try:
                adjustment = InventoryAdjustment(
                    sku=line.sku,
                    delta=line.quantity,  # Positive delta to add back to inventory
                    reason=f"Order {order.order_id} changed from fulfilled to approved",
                    performed_by="system",
                    performed_at=datetime.now(),
                )
                inventory_service.adjust_inventory(adjustment)
            except ValueError as e:
                # Log error but continue with other items
                # This handles cases where product doesn't exist
                LOG.warning(f"Failed to restore inventory for SKU {line.sku} in order {order.order_id}: {e}")
            except Exception as e:
                # Log unexpected errors
                LOG.error(f"Unexpected error restoring inventory for SKU {line.sku} in order {order.order_id}: {e}", exc_info=True)

    @staticmethod
    def _deduct_inventory_for_order(order: Order) -> None:
        """Deduct inventory quantities for all products in an order when it's fulfilled."""
        from api.features.inventory.inventory_service import InventoryService
        from api.features.inventory.inventory_model import InventoryAdjustment
        from api.core.config import BusinessLogicConfig

        inventory_service = InventoryService(BusinessLogicConfig.from_env())
        
        # Deduct inventory for each line item in the order
        for line in order.lines:
            try:
                adjustment = InventoryAdjustment(
                    sku=line.sku,
                    delta=-line.quantity,  # Negative delta to deduct from inventory
                    reason=f"Order {order.order_id} fulfilled",
                    performed_by="system",
                    performed_at=datetime.now(),
                )
                inventory_service.adjust_inventory(adjustment)
            except ValueError as e:
                # Log error but continue with other items
                # This handles cases where product doesn't exist or insufficient stock
                import logging
                LOG = logging.getLogger(__name__)
                LOG.warning(f"Failed to deduct inventory for SKU {line.sku} in order {order.order_id}: {e}")
            except Exception as e:
                # Log unexpected errors
                import logging
                LOG = logging.getLogger(__name__)
                LOG.error(f"Unexpected error deducting inventory for SKU {line.sku} in order {order.order_id}: {e}")


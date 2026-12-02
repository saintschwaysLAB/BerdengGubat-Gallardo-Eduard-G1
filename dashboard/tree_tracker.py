from decimal import Decimal


TREE_COST_PER_TREE = Decimal("100.00")


def estimate_tree_count(donation_total):
    total = donation_total or Decimal("0.00")
    return int(total // TREE_COST_PER_TREE)

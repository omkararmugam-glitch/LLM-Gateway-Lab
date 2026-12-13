from app.config import prices


def cost(tier, i, o, table=None):
    a, b = (table or prices)[tier]
    return (a * i + b * o) / 1e6

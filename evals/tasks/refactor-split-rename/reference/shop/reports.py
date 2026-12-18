"""Small reports for the shop team."""
from shop.pricing import TAX_RATES, format_price
from shop.shipping import BASE_RATES, ZONES, zone_for


def shipping_rate_table():
    """One line per zone with its base rate, cheapest first."""
    rows = sorted(BASE_RATES.items(), key=lambda item: item[1])
    return [f"{zone}: {format_price(rate)}" for zone, rate in rows]


def countries_by_zone():
    """Country codes grouped by shipping zone."""
    result = {}
    for country in sorted(ZONES):
        result.setdefault(zone_for(country), []).append(country)
    return result


def vat_table():
    """VAT rate per country, as whole percents."""
    return [f"{country}: {rate * 100:.0f}%" for country, rate in sorted(TAX_RATES.items())]

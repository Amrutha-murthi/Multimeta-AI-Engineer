import statistics
import logging

logger = logging.getLogger(__name__)

class PriceAnalyzer:
    def __init__(self):
        self.severity_multipliers = {
            'none': 1.0,
            'minor': 0.9,
            'moderate': 0.7,
            'severe': 0.5
        }

    def calculate_valuation(self, price_data, severity):
        """Calculate car valuation based on market data and damage severity"""
        try:
            listings = price_data.get('listings', [])
            
            if not listings:
                return self._get_fallback_valuation(severity)
            
            # Extract prices and calculate statistics
            prices = [listing['price'] for listing in listings]
            
            avg_price = statistics.mean(prices)
            median_price = statistics.median(prices)
            min_price = min(prices)
            max_price = max(prices)
            
            # Apply damage multiplier
            multiplier = self.severity_multipliers.get(severity, 0.7)
            adjusted_price = median_price * multiplier
            
            # Get top 3 similar cars (closest to median price)
            similar_cars = self._get_similar_cars(listings, median_price)
            
            return {
                'market_average': round(avg_price, 2),
                'market_median': round(median_price, 2),
                'price_range': {
                    'min': round(min_price, 2),
                    'max': round(max_price, 2)
                },
                'damage_severity': severity,
                'damage_multiplier': multiplier,
                'adjusted_value': round(adjusted_price, 2),
                'similar_cars': similar_cars,
                'total_listings_analyzed': len(listings)
            }
            
        except Exception as e:
            logger.error(f"Error in valuation calculation: {str(e)}")
            return self._get_fallback_valuation(severity)

    def _get_similar_cars(self, listings, target_price, count=3):
        """Get cars with prices closest to target price"""
        # Calculate price differences
        for listing in listings:
            listing['price_diff'] = abs(listing['price'] - target_price)
        
        # Sort by price difference and return top matches
        sorted_listings = sorted(listings, key=lambda x: x['price_diff'])
        return sorted_listings[:count]

    def _get_fallback_valuation(self, severity):
        """Provide fallback valuation when no market data available"""
        base_value = 500000  # Fallback base value
        multiplier = self.severity_multipliers.get(severity, 0.7)
        adjusted_value = base_value * multiplier
        
        return {
            'market_average': base_value,
            'market_median': base_value,
            'price_range': {
                'min': base_value * 0.7,
                'max': base_value * 1.3
            },
            'damage_severity': severity,
            'damage_multiplier': multiplier,
            'adjusted_value': adjusted_value,
            'similar_cars': [],
            'total_listings_analyzed': 0,
            'note': 'Using estimated valuation due to limited market data'
        }
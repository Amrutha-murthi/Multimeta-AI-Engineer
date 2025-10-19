import requests
from bs4 import BeautifulSoup
import json
import time
import logging
from urllib.parse import quote
import re

logger = logging.getLogger(__name__)

class CarPriceScraper:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        self.search_engines = [
            self._search_olx,
            self._search_cars24,
            self._search_cardekho
        ]

    def search_car_prices(self, car_data):
        """Search for car prices across multiple platforms"""
        all_listings = []
        
        for search_func in self.search_engines:
            try:
                listings = search_func(car_data)
                all_listings.extend(listings)
                time.sleep(1)  # Be respectful to servers
            except Exception as e:
                logger.warning(f"Search function {search_func.__name__} failed: {str(e)}")
                continue
        
        return {
            'listings': all_listings,
            'search_summary': {
                'total_listings': len(all_listings),
                'sources_searched': len(self.search_engines)
            }
        }

    def _search_olx(self, car_data):
        """Search OLX for car prices (simulated - in real implementation, use actual scraping)"""
        # This is a simulation - actual implementation would involve proper web scraping
        # For assessment purposes, we'll return mock data
        make = car_data['make'].lower()
        model = car_data['model'].lower()
        year = int(car_data['year'])
        mileage = int(car_data['mileage'])
        
        # Simulate different car conditions and prices
        base_price = self._estimate_base_price(make, model, year, mileage)
        
        listings = []
        conditions = ['Excellent', 'Good', 'Fair']
        
        for i, condition in enumerate(conditions):
            price_variation = 1.0 - (i * 0.1)  # Price decreases with worse condition
            price = base_price * price_variation
            
            listings.append({
                'source': 'OLX',
                'title': f'{year} {make.title()} {model.title()} {condition} Condition',
                'price': round(price, 2),
                'location': 'Major City',
                'condition': condition,
                'mileage': mileage + (i * 5000),
                'url': f'https://olx.example.com/car-{i}',
                'year': year
            })
        
        return listings

    def _search_cars24(self, car_data):
        """Search Cars24 for car prices (simulated)"""
        make = car_data['make'].lower()
        model = car_data['model'].lower()
        year = int(car_data['year'])
        mileage = int(car_data['mileage'])
        
        base_price = self._estimate_base_price(make, model, year, mileage) * 1.1  # Cars24 typically higher
        
        listings = []
        for i in range(2):
            price = base_price * (0.95 + (i * 0.05))
            
            listings.append({
                'source': 'Cars24',
                'title': f'{year} {make.title()} {model.title()} Certified',
                'price': round(price, 2),
                'location': 'Metro City',
                'condition': 'Certified',
                'mileage': mileage + (i * 3000),
                'url': f'https://cars24.example.com/car-{i}',
                'year': year
            })
        
        return listings

    def _search_cardekho(self, car_data):
        """Search CarDekho for car prices (simulated)"""
        make = car_data['make'].lower()
        model = car_data['model'].lower()
        year = int(car_data['year'])
        mileage = int(car_data['mileage'])
        
        base_price = self._estimate_base_price(make, model, year, mileage)
        
        listings = []
        for i in range(3):
            price = base_price * (0.85 + (i * 0.08))
            
            listings.append({
                'source': 'CarDekho',
                'title': f'{year} {make.title()} {model.title()} Well Maintained',
                'price': round(price, 2),
                'location': 'Various Cities',
                'condition': 'Good',
                'mileage': mileage + (i * 7000),
                'url': f'https://cardekho.example.com/car-{i}',
                'year': year
            })
        
        return listings

    def _estimate_base_price(self, make, model, year, mileage):
        """Estimate base price based on car specifications"""
        # Simple pricing model - in real implementation, use more sophisticated calculation
        base_year_price = 500000  # Base price for current year
        age_depreciation = (2025 - year) * 0.08  # 8% depreciation per year
        mileage_depreciation = (mileage / 10000) * 0.05  # 5% per 10,000 km
        
        brand_multiplier = 1.0
        if make in ['toyota', 'honda', 'hyundai']:
            brand_multiplier = 1.1
        elif make in ['maruti', 'tata', 'mahindra']:
            brand_multiplier = 0.9
        
        model_multiplier = 1.0
        if model in ['civic', 'corolla', 'creta']:
            model_multiplier = 1.2
        elif model in ['swift', 'alto', 'wagonr']:
            model_multiplier = 0.8
        
        price = base_year_price * (1 - age_depreciation) * (1 - mileage_depreciation) * brand_multiplier * model_multiplier
        
        return max(price, 100000)  # Minimum price 1 lakh
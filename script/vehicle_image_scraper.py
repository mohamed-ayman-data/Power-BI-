import requests
import csv
import time
import re
from urllib.parse import quote, urljoin
from typing import Dict, List, Optional, Tuple
import json

class VehicleImageScraper:
    """
    Professional vehicle image scraper that finds high-quality studio shots
    from multiple angles (front, side, back) for Power BI dashboards.
    """
    
    def __init__(self, delay_between_requests: float = 2.0):
        """
        Initialize the scraper with configuration.
        
        Args:
            delay_between_requests: Seconds to wait between requests (2.0 for safety)
        """
        self.delay = delay_between_requests
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        
        # Cache to avoid redundant searches
        self.cache = {}
        
        # Statistics
        self.stats = {
            'total_processed': 0,
            'complete_views': 0,  # All 3 angles found
            'partial_views': 0,   # 1-2 angles found
            'no_views': 0         # No angles found
        }
    
    def clean_model_name(self, model_name: str) -> str:
        """
        Clean model name for better search results.
        Removes technical specs that might confuse image search.
        
        Args:
            model_name: Raw model name with specs
            
        Returns:
            Cleaned model name for searching
        """
        # Remove battery capacity (50 kWh, 75 kWh, etc.)
        cleaned = re.sub(r'\d+\s*kWh?', '', model_name)
        
        # Remove model year references (MY26, MY25, etc.)
        cleaned = re.sub(r'\(MY\d+\)', '', cleaned)
        cleaned = re.sub(r'MY\d+', '', cleaned)
        
        # Remove motor configuration details for cleaner search
        # But keep important model identifiers
        cleaned = re.sub(r'Long Range|Single Motor|Dual Motor|Performance', '', cleaned)
        
        # Remove extra whitespace
        cleaned = ' '.join(cleaned.split())
        
        return cleaned.strip()
    
    def search_wikimedia_images(self, brand: str, model: str) -> Dict[str, Optional[str]]:
        """
        Search Wikimedia Commons for vehicle images.
        Wikimedia has excellent quality automotive photography.
        
        Args:
            brand: Vehicle brand (e.g., "Polestar")
            model: Vehicle model (e.g., "2")
            
        Returns:
            Dictionary with URLs for different angles
        """
        try:
            api_url = "https://commons.wikimedia.org/w/api.php"
            
            # Clean model name for better search
            clean_model = self.clean_model_name(model)
            
            # Search queries with different variations
            search_queries = [
                f"{brand} {clean_model}",
                f"{brand} {model.split()[0]}",  # Just the base model
                f"{brand} {clean_model} car"
            ]
            
            all_images = []
            
            for query in search_queries:
                params = {
                    'action': 'query',
                    'format': 'json',
                    'list': 'search',
                    'srsearch': query,
                    'srnamespace': '6',  # File namespace
                    'srlimit': '20'      # Get more results for better angle coverage
                }
                
                response = self.session.get(api_url, params=params, timeout=15)
                response.raise_for_status()
                data = response.json()
                
                if 'query' in data and 'search' in data['query']:
                    for result in data['query']['search']:
                        title = result['title']
                        
                        # Filter for actual car photos (not logos or diagrams)
                        if any(word in title.lower() for word in ['jpg', 'jpeg', 'png']):
                            img_url = self._get_wikimedia_image_url(title)
                            if img_url:
                                all_images.append({
                                    'url': img_url,
                                    'title': title.lower()
                                })
                
                time.sleep(0.5)  # Brief pause between searches
            
            # Now categorize images by angle
            return self._categorize_images_by_angle(all_images)
            
        except Exception as e:
            print(f"  ✗ Wikimedia search error: {str(e)}")
            return {'front': None, 'side': None, 'back': None}
    
    def _categorize_images_by_angle(self, images: List[Dict]) -> Dict[str, Optional[str]]:
        """
        Categorize found images into front, side, and back views.
        Uses filename analysis and smart heuristics.
        
        Args:
            images: List of image dictionaries with URLs and titles
            
        Returns:
            Dictionary mapping angle to URL
        """
        result = {'front': None, 'side': None, 'back': None}
        
        # Keywords that indicate angle in filename
        angle_keywords = {
            'front': ['front', 'frontal', 'face', 'head-on', 'front view', 'vl'],
            'side': ['side', 'profile', 'lateral', 'side view', 'seitlich', 'fl', 'hl'],
            'back': ['back', 'rear', 'tail', 'back view', 'heck', 'hr']
        }
        
        # First pass: explicit angle mentions
        for angle, keywords in angle_keywords.items():
            if result[angle] is None:  # Only if we haven't found this angle yet
                for img in images:
                    title = img['title']
                    if any(keyword in title for keyword in keywords):
                        if self._validate_image_url(img['url']):
                            result[angle] = img['url']
                            break
        
        # Second pass: if we still don't have all angles, use any valid images
        # This ensures we get SOME images even if angles aren't perfectly labeled
        if result['side'] is None and len(images) > 0:
            # Prioritize side view as it's most informative
            for img in images:
                if self._validate_image_url(img['url']):
                    # Avoid images that are clearly front/back
                    title = img['title']
                    if not any(kw in title for kw in angle_keywords['front'] + angle_keywords['back']):
                        result['side'] = img['url']
                        break
        
        return result
    
    def _get_wikimedia_image_url(self, file_title: str) -> Optional[str]:
        """
        Get direct image URL from Wikimedia file title.
        
        Args:
            file_title: Wikimedia file title
            
        Returns:
            Direct URL to high-resolution image
        """
        try:
            api_url = "https://commons.wikimedia.org/w/api.php"
            params = {
                'action': 'query',
                'format': 'json',
                'titles': file_title,
                'prop': 'imageinfo',
                'iiprop': 'url|size',
                'iiurlwidth': '1200'  # Request large size (800-1200px)
            }
            
            response = self.session.get(api_url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            pages = data.get('query', {}).get('pages', {})
            for page in pages.values():
                if 'imageinfo' in page:
                    # Prefer thumburl (resized) for consistent sizing
                    return page['imageinfo'][0].get('thumburl') or page['imageinfo'][0].get('url')
            
            return None
            
        except Exception as e:
            return None
    
    def search_manufacturer_pattern(self, brand: str, model: str) -> Dict[str, Optional[str]]:
        """
        Try to find images using common manufacturer website URL patterns.
        Many manufacturers use predictable URL structures for press images.
        
        Args:
            brand: Vehicle brand
            model: Vehicle model
            
        Returns:
            Dictionary with URLs for different angles
        """
        try:
            # Clean model name
            clean_model = self.clean_model_name(model)
            model_slug = clean_model.lower().replace(' ', '-')
            brand_lower = brand.lower()
            
            # Common CDN patterns for automotive press images
            potential_patterns = [
                f"https://www.{brand_lower}.com/content/dam/images/{model_slug}",
                f"https://cdn.{brand_lower}.com/vehicles/{model_slug}",
                f"https://media.{brand_lower}.com/image/{model_slug}",
            ]
            
            result = {'front': None, 'side': None, 'back': None}
            
            # Try different angle suffixes
            angle_suffixes = {
                'front': ['front', 'f', '01'],
                'side': ['side', 's', 'profile', '02'],
                'back': ['rear', 'r', 'back', '03']
            }
            
            for base_url in potential_patterns:
                for angle, suffixes in angle_suffixes.items():
                    if result[angle] is None:
                        for suffix in suffixes:
                            test_url = f"{base_url}-{suffix}.jpg"
                            if self._validate_image_url(test_url):
                                result[angle] = test_url
                                break
            
            return result
            
        except Exception as e:
            return {'front': None, 'side': None, 'back': None}
    
    def search_automotive_databases(self, brand: str, model: str) -> Dict[str, Optional[str]]:
        """
        Search automotive database websites that aggregate vehicle images.
        These sites often have comprehensive, high-quality studio shots.
        
        Args:
            brand: Vehicle brand
            model: Vehicle model
            
        Returns:
            Dictionary with URLs for different angles
        """
        # Note: This is a placeholder for database integration
        # In production, you might integrate with:
        # - Edmunds API
        # - Car and Driver database
        # - AutoTrader image library
        # - Manufacturer press kits
        
        # For now, return empty results
        # You can expand this with actual API integrations if you have keys
        return {'front': None, 'side': None, 'back': None}
    
    def _validate_image_url(self, url: str) -> bool:
        """
        Validate that URL points to an accessible, large image.
        
        Args:
            url: Image URL to validate
            
        Returns:
            True if URL is valid and image is accessible
        """
        try:
            response = self.session.head(url, timeout=5, allow_redirects=True)
            
            if response.status_code != 200:
                return False
            
            # Check content type
            content_type = response.headers.get('Content-Type', '').lower()
            if 'image' not in content_type:
                return False
            
            # Check size - we want reasonably large images (at least 50KB)
            content_length = response.headers.get('Content-Length')
            if content_length:
                size_kb = int(content_length) / 1024
                if size_kb < 50:  # Skip very small images
                    return False
            
            return True
            
        except Exception:
            return False
    
    def find_vehicle_images(self, brand: str, model: str) -> Dict:
        """
        Main method to find vehicle images from all angles.
        Tries multiple sources with smart fallback.
        
        Args:
            brand: Vehicle brand
            model: Full vehicle model name
            
        Returns:
            Dictionary with all image URLs and metadata
        """
        print(f"\nSearching images for: {brand} {model}")
        
        # Check cache
        cache_key = f"{brand}_{model}"
        if cache_key in self.cache:
            print(f"  ✓ Found in cache")
            return self.cache[cache_key]
        
        # Initialize result
        angles = {'front': None, 'side': None, 'back': None}
        source_used = "None"
        
        # Try each source in order
        sources = [
            ('Wikimedia Commons', self.search_wikimedia_images),
            ('Manufacturer Patterns', self.search_manufacturer_pattern),
            ('Automotive Databases', self.search_automotive_databases),
        ]
        
        for source_name, search_func in sources:
            print(f"  → Trying {source_name}...")
            
            try:
                found_angles = search_func(brand, model)
                
                # Fill in any missing angles
                for angle in ['front', 'side', 'back']:
                    if angles[angle] is None and found_angles.get(angle):
                        angles[angle] = found_angles[angle]
                        print(f"    ✓ Found {angle} view")
                
                # Update source if we found anything from this source
                if any(found_angles.values()):
                    if source_used == "None":
                        source_used = source_name
                    else:
                        source_used = f"{source_used}, {source_name}"
                
                # If we have all three angles, we're done!
                if all(angles.values()):
                    print(f"  ✓ Complete! All 3 angles found")
                    break
                    
            except Exception as e:
                print(f"  ✗ Error with {source_name}: {str(e)}")
            
            time.sleep(self.delay)
        
        # Determine status
        found_count = sum(1 for v in angles.values() if v is not None)
        if found_count == 3:
            status = "Complete"
            self.stats['complete_views'] += 1
        elif found_count > 0:
            status = "Partial"
            self.stats['partial_views'] += 1
            print(f"  ⚠ Partial: Found {found_count}/3 angles")
        else:
            status = "Not Found"
            self.stats['no_views'] += 1
            print(f"  ✗ No images found")
        
        # Prepare result
        result = {
            'brand': brand,
            'model': model,
            'front_view_url': angles['front'] or '',
            'side_view_url': angles['side'] or '',
            'back_view_url': angles['back'] or '',
            'status': status,
            'source': source_used,
            'angles_found': found_count
        }
        
        # Cache and return
        self.cache[cache_key] = result
        self.stats['total_processed'] += 1
        
        return result
    
    def process_vehicles_file(self, input_file: str, output_file: str):
        """
        Process all vehicles from input file and save results to CSV.
        
        Args:
            input_file: Path to vehicles.txt file (tab-separated: Brand\tModel)
            output_file: Path to output CSV file
        """
        print(f"\n{'='*70}")
        print(f"Vehicle Multi-Angle Image Scraper")
        print(f"{'='*70}\n")
        
        # Read vehicles from file
        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                lines = [line.strip() for line in f if line.strip()]
                
            # Parse brand and model (assuming tab-separated)
            vehicles = []
            for line in lines:
                parts = line.split('\t')
                if len(parts) >= 2:
                    vehicles.append({
                        'brand': parts[0].strip(),
                        'model': parts[1].strip()
                    })
                    
        except FileNotFoundError:
            print(f"✗ Error: File '{input_file}' not found!")
            return
        
        print(f"Found {len(vehicles)} vehicles to process\n")
        
        # Process each vehicle
        results = []
        for i, vehicle in enumerate(vehicles, 1):
            print(f"[{i}/{len(vehicles)}] {'-'*60}")
            result = self.find_vehicle_images(vehicle['brand'], vehicle['model'])
            results.append(result)
        
        # Save to CSV
        self._save_to_csv(results, output_file)
        
        # Print summary
        self._print_summary(results)
    
    def _save_to_csv(self, results: List[Dict], output_file: str):
        """
        Save results to CSV with proper formatting for Power BI.
        
        Args:
            results: List of vehicle image data
            output_file: Output CSV filename
        """
        try:
            with open(output_file, 'w', newline='', encoding='utf-8') as f:
                fieldnames = [
                    'brand',
                    'model',
                    'front_view_url',
                    'side_view_url',
                    'back_view_url',
                    'status',
                    'source',
                    'angles_found'
                ]
                
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(results)
            
            print(f"\n✓ Results saved to: {output_file}")
            
        except Exception as e:
            print(f"\n✗ Error saving CSV: {str(e)}")
    
    def _print_summary(self, results: List[Dict]):
        """
        Print detailed summary statistics.
        
        Args:
            results: List of vehicle image data
        """
        print(f"\n{'='*70}")
        print(f"SUMMARY STATISTICS")
        print(f"{'='*70}")
        print(f"Total vehicles processed: {self.stats['total_processed']}")
        print(f"")
        print(f"Complete (all 3 angles): {self.stats['complete_views']} "
              f"({self.stats['complete_views']/self.stats['total_processed']*100:.1f}%)")
        print(f"Partial (1-2 angles):    {self.stats['partial_views']} "
              f"({self.stats['partial_views']/self.stats['total_processed']*100:.1f}%)")
        print(f"Not found (0 angles):    {self.stats['no_views']} "
              f"({self.stats['no_views']/self.stats['total_processed']*100:.1f}%)")
        print(f"{'='*70}\n")
        
        # Show vehicles with issues
        incomplete = [r for r in results if r['status'] != 'Complete']
        if incomplete:
            print(f"⚠ Vehicles needing attention ({len(incomplete)}):")
            print(f"{'-'*70}")
            for vehicle in incomplete:
                print(f"  • {vehicle['brand']} {vehicle['model']}")
                print(f"    Status: {vehicle['status']} ({vehicle['angles_found']}/3 angles)")
                if vehicle['front_view_url']:
                    print(f"    Has: Front")
                if vehicle['side_view_url']:
                    print(f"    Has: Side")
                if vehicle['back_view_url']:
                    print(f"    Has: Back")
                print()


def main():
    """
    Main execution function.
    """
    # Configuration
    INPUT_FILE = 'vehicles.txt'
    OUTPUT_FILE = 'vehicle_images.csv'
    
    print("\n" + "="*70)
    print("VEHICLE IMAGE SCRAPER - SETUP INSTRUCTIONS")
    print("="*70)
    print("\nYour input file should be formatted as:")
    print("Brand[TAB]Model")
    print("\nExample:")
    print("Peugeot\te-Traveller L2 50 kWh")
    print("Polestar\t2 Long Range Dual Motor (MY26)")
    print("Porsche\tTaycan 4S")
    print("\nPress Enter to start processing...")
    input()
    
    # Create scraper instance
    scraper = VehicleImageScraper(delay_between_requests=2.0)
    
    # Process all vehicles
    scraper.process_vehicles_file(INPUT_FILE, OUTPUT_FILE)
    
    print("\n" + "="*70)
    print("PROCESS COMPLETED!")
    print("="*70)
    print(f"\n✓ Import '{OUTPUT_FILE}' into Power BI")
    print(f"✓ Set URL columns as 'Web URL' data type")
    print(f"✓ Use Image visual to display vehicle photos")
    print("\nTip: For best results in Power BI, use the 'side_view_url' column")
    print("     as it typically provides the most recognizable vehicle view.")
    print()


if __name__ == "__main__":
    main()
    
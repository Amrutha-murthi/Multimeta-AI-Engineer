import cv2
import numpy as np
import os
import logging

logger = logging.getLogger(__name__)

class DamageDetector:
    def __init__(self):
        self.min_contour_area = 200
        self.severity_thresholds = {
            'minor': 500,
            'moderate': 2000,
            'severe': 5000
        }
        self.severity_multipliers = {
            'minor': 0.9,
            'moderate': 0.7,
            'severe': 0.5
        }

    def detect_damage(self, image_path):
        """Detect visible damage only on car surface"""
        try:
            image = cv2.imread(image_path)
            if image is None:
                raise ValueError("Could not read image file")

            image = cv2.resize(image, (800, 600))
            original = image.copy()

            # Step 1: Find car area
            car_mask = self._find_car_mask(image)
            if car_mask is None:
                logger.warning("No car found in image")
                return self._no_damage_result(image_path, original)

            # Step 2: Mask to car only
            car_only = cv2.bitwise_and(image, image, mask=car_mask)

            # Step 3: Detect damage inside car area
            damage_result = self._detect_damage_on_car_only(car_only, car_mask)

            # Step 4: Draw results
            self._draw_final_results(original, car_mask, damage_result['damage_regions'], damage_result['severity'])

            # Save processed image
            processed_image_path = self._save_processed_image(image_path, original)
            damage_result['processed_image_path'] = processed_image_path
            return damage_result

        except Exception as e:
            logger.error(f"Error in damage detection: {str(e)}")
            return self._no_damage_result(image_path, image)

    def _find_car_mask(self, image):
        """Find car using color segmentation and largest contour filtering"""
        try:
            h, w = image.shape[:2]
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

            # Common car color masks
            color_masks = []
            # Gray/silver
            color_masks.append(cv2.inRange(hsv, np.array([0, 0, 50]), np.array([180, 50, 200])))
            # White
            color_masks.append(cv2.inRange(hsv, np.array([0, 0, 200]), np.array([180, 50, 255])))
            # Black
            color_masks.append(cv2.inRange(hsv, np.array([0, 0, 0]), np.array([180, 255, 50])))
            # Red
            red_mask1 = cv2.inRange(hsv, np.array([0, 50, 50]), np.array([10, 255, 255]))
            red_mask2 = cv2.inRange(hsv, np.array([170, 50, 50]), np.array([180, 255, 255]))
            color_masks.append(cv2.bitwise_or(red_mask1, red_mask2))
            # Blue
            color_masks.append(cv2.inRange(hsv, np.array([100, 50, 50]), np.array([130, 255, 255])))

            car_mask = np.zeros((h, w), dtype=np.uint8)
            for mask in color_masks:
                car_mask = cv2.bitwise_or(car_mask, mask)

            # Remove background colors (green, sky, brown)
            lower_green, upper_green = np.array([35, 40, 40]), np.array([85, 255, 255])
            lower_sky, upper_sky = np.array([100, 30, 150]), np.array([130, 100, 255])
            lower_brown, upper_brown = np.array([10, 50, 20]), np.array([20, 255, 200])

            background = cv2.bitwise_or(
                cv2.inRange(hsv, lower_green, upper_green),
                cv2.inRange(hsv, lower_sky, upper_sky)
            )
            background = cv2.bitwise_or(background, cv2.inRange(hsv, lower_brown, upper_brown))
            car_mask = cv2.bitwise_and(car_mask, cv2.bitwise_not(background))

            # Morph cleanup
            kernel = np.ones((7, 7), np.uint8)
            car_mask = cv2.morphologyEx(car_mask, cv2.MORPH_CLOSE, kernel)
            car_mask = cv2.morphologyEx(car_mask, cv2.MORPH_OPEN, kernel)

            # Largest contour = car
            contours, _ = cv2.findContours(car_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not contours:
                return None

            largest = max(contours, key=cv2.contourArea)
            x, y, cw, ch = cv2.boundingRect(largest)
            area = cw * ch
            aspect = cw / ch

            if area < (w * h * 0.1) or aspect < 1.0 or aspect > 4.0:
                return None

            final_mask = np.zeros((h, w), dtype=np.uint8)
            cv2.drawContours(final_mask, [largest], -1, 255, -1)
            final_mask = cv2.morphologyEx(final_mask, cv2.MORPH_CLOSE, kernel)

            return final_mask

        except Exception as e:
            logger.warning(f"Car mask creation failed: {str(e)}")
            return None

    def _detect_damage_on_car_only(self, car_only_image, car_mask):
        """Detect damage ONLY on the car surface with enhanced local contrast"""
        damage_regions = []

        try:
            h, w = car_only_image.shape[:2]
            gray = cv2.cvtColor(car_only_image, cv2.COLOR_BGR2GRAY)

            # Enhance local contrast for subtle dents
            clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
            gray_eq = clahe.apply(gray)

            # Edge detection (scratches, dent outlines)
            edges = cv2.Canny(gray_eq, 60, 160)
            edges = cv2.bitwise_and(edges, edges, mask=car_mask)
            kernel = np.ones((3, 3), np.uint8)
            edges = cv2.dilate(edges, kernel, iterations=1)
            edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel, iterations=1)

            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for contour in contours:
                area = cv2.contourArea(contour)
                if self.min_contour_area < area < 6000:
                    x, y, w, h = cv2.boundingRect(contour)
                    region = car_only_image[y:y+h, x:x+w]
                    if self._verify_damage(contour, region):
                        damage_regions.append({
                            'bbox': (x, y, w, h),
                            'area': area,
                            'type': 'edge',
                            'center': (x + w//2, y + h//2)
                        })

            # Texture anomaly detection (surface irregularities)
            blur = cv2.GaussianBlur(gray_eq, (9, 9), 0)
            diff = cv2.absdiff(gray_eq, blur)
            _, anomaly_mask = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)
            anomaly_mask = cv2.bitwise_and(anomaly_mask, car_mask)

            contours, _ = cv2.findContours(anomaly_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for contour in contours:
                area = cv2.contourArea(contour)
                if 200 < area < 4000:
                    x, y, w, h = cv2.boundingRect(contour)
                    damage_regions.append({
                        'bbox': (x, y, w, h),
                        'area': area,
                        'type': 'texture',
                        'center': (x + w//2, y + h//2)
                    })

            filtered_regions = self._filter_damage_regions(damage_regions)
            total_area = sum(region['area'] for region in filtered_regions)
            severity = self._calculate_severity(total_area, len(filtered_regions))

            return {
                'damage_detected': len(filtered_regions) > 0,
                'damage_regions': filtered_regions,
                'total_damage_area': total_area,
                'severity': severity,
                'severity_multiplier': self.severity_multipliers[severity]
            }

        except Exception as e:
            logger.error(f"Damage detection failed: {str(e)}")
            return {'damage_detected': False, 'damage_regions': [], 'total_damage_area': 0, 'severity': 'none'}

    def _verify_damage(self, contour, region_image):
        """Verify potential damage region using shape and texture"""
        try:
            area = cv2.contourArea(contour)
            perimeter = cv2.arcLength(contour, True)
            if perimeter == 0:
                return False

            circularity = 4 * np.pi * area / (perimeter * perimeter)
            x, y, w, h = cv2.boundingRect(contour)
            aspect_ratio = w / h if h > 0 else 0

            if not (0.05 < circularity < 0.9 and 0.2 < aspect_ratio < 4.0):
                return False

            if region_image.size > 0:
                gray_region = cv2.cvtColor(region_image, cv2.COLOR_BGR2GRAY)
                variance = np.var(gray_region)
                if variance < 50:
                    return False

            return True
        except:
            return False

    def _filter_damage_regions(self, regions):
        """Remove overlapping/duplicate detections"""
        if not regions:
            return []
        filtered, used = [], []
        for region in regions:
            x, y, w, h = region['bbox']
            c = (x + w//2, y + h//2)
            if all(np.sqrt((c[0]-uc[0])**2 + (c[1]-uc[1])**2) >= 30 for uc in used):
                filtered.append(region)
                used.append(c)
        return filtered

    def _draw_final_results(self, image, car_mask, damage_regions, severity):
        """Draw detected damage boxes and car boundary"""
        contours, _ = cv2.findContours(car_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            cv2.drawContours(image, contours, -1, (0, 255, 0), 2)
            cv2.putText(image, f'Car Area', (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        for i, d in enumerate(damage_regions):
            x, y, w, h = d['bbox']
            cv2.rectangle(image, (x, y), (x+w, y+h), (0, 0, 255), 2)
            cv2.putText(image, f'Damage {i+1}', (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

        cv2.putText(image, f'Severity: {severity.upper()}', (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

    def _calculate_severity(self, total_area, region_count):
        """Calculate overall damage severity"""
        if total_area == 0 or region_count == 0:
            return 'none'
        elif total_area < self.severity_thresholds['minor']:
            return 'minor'
        elif total_area < self.severity_thresholds['moderate']:
            return 'moderate'
        else:
            return 'severe'

    def _save_processed_image(self, original_path, processed_image):
        """Save processed image to static/uploads"""
        filename = os.path.basename(original_path)
        name, ext = os.path.splitext(filename)
        processed_filename = f"{name}_processed{ext}"
        output_dir = os.path.join('static', 'uploads')
        os.makedirs(output_dir, exist_ok=True)
        processed_path = os.path.join(output_dir, processed_filename)
        cv2.imwrite(processed_path, processed_image)
        return f"uploads/{processed_filename}"

    def _no_damage_result(self, image_path, image):
        """Fallback result if no damage detected"""
        processed_image_path = self._save_processed_image(image_path, image)
        return {
            'damage_detected': False,
            'damage_regions': [],
            'total_damage_area': 0,
            'severity': 'none',
            'severity_multiplier': 1.0,
            'processed_image_path': processed_image_path
        }

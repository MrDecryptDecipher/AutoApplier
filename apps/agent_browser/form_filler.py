"""
📝 AutoApplier-X Form Filler
Intelligent form filling with field detection and data mapping
"""

import re
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
import structlog
from .browser_engine import BrowserEngine
from ..shared import get_logger

logger = structlog.get_logger(__name__)


@dataclass
class FormField:
    """Form field information"""
    selector: str
    field_type: str  # text, email, tel, select, radio, checkbox, file
    label: str
    placeholder: str
    required: bool
    value: Optional[str] = None


@dataclass
class FormData:
    """Complete form data structure"""
    personal_info: Dict[str, str]
    work_info: Dict[str, str]
    preferences: Dict[str, str]
    files: Dict[str, str]  # field_name -> file_path


class FormFiller:
    """
    Intelligent form filling system
    Detects form fields and fills them with appropriate data
    """
    
    def __init__(self, browser_engine: BrowserEngine):
        self.browser_engine = browser_engine
        
        # Field detection patterns
        self.field_patterns = {
            'first_name': [
                r'first.*name', r'fname', r'given.*name', r'forename'
            ],
            'last_name': [
                r'last.*name', r'lname', r'surname', r'family.*name'
            ],
            'full_name': [
                r'^name$', r'full.*name', r'complete.*name'
            ],
            'email': [
                r'email', r'e-mail', r'mail'
            ],
            'phone': [
                r'phone', r'tel', r'mobile', r'cell'
            ],
            'address': [
                r'address', r'street', r'addr'
            ],
            'city': [
                r'city', r'locality', r'town'
            ],
            'state': [
                r'state', r'province', r'region'
            ],
            'zip_code': [
                r'zip', r'postal', r'postcode'
            ],
            'country': [
                r'country', r'nation'
            ],
            'linkedin': [
                r'linkedin', r'linked.*in'
            ],
            'github': [
                r'github', r'git.*hub'
            ],
            'website': [
                r'website', r'portfolio', r'url', r'homepage'
            ],
            'resume': [
                r'resume', r'cv', r'curriculum'
            ],
            'cover_letter': [
                r'cover.*letter', r'motivation.*letter'
            ],
            'salary': [
                r'salary', r'compensation', r'pay', r'wage'
            ],
            'availability': [
                r'availability', r'start.*date', r'notice'
            ],
            'work_authorization': [
                r'work.*auth', r'visa', r'sponsor', r'eligible'
            ],
            'relocate': [
                r'relocate', r'relocation', r'move'
            ]
        }
        
        # Common dropdown values
        self.dropdown_values = {
            'work_authorization': {
                'yes': ['yes', 'authorized', 'eligible', 'citizen', 'permanent'],
                'no': ['no', 'not authorized', 'require sponsorship', 'visa required']
            },
            'relocate': {
                'yes': ['yes', 'willing', 'open to relocation'],
                'no': ['no', 'not willing', 'prefer not to']
            },
            'experience_level': {
                'entry': ['entry', 'junior', '0-2 years', 'new grad'],
                'mid': ['mid', 'intermediate', '3-5 years', 'experienced'],
                'senior': ['senior', 'lead', '5+ years', 'expert']
            }
        }
        
        logger.info("Form Filler initialized")
    
    async def detect_form_fields(self, session_id: str) -> List[FormField]:
        """
        Detect all form fields on the current page
        
        Args:
            session_id: Browser session ID
            
        Returns:
            List of detected form fields
        """
        try:
            page = await self.browser_engine.get_page(session_id)
            fields = []
            
            # Get all input elements
            inputs = await page.query_selector_all('input, select, textarea')
            
            for input_elem in inputs:
                try:
                    field = await self._analyze_form_element(input_elem)
                    if field:
                        fields.append(field)
                except Exception as e:
                    logger.warning("Error analyzing form element", error=str(e))
                    continue
            
            logger.info("Form fields detected", count=len(fields), session_id=session_id)
            return fields
            
        except Exception as e:
            logger.error("Form field detection failed", session_id=session_id, error=str(e))
            return []
    
    async def _analyze_form_element(self, element) -> Optional[FormField]:
        """Analyze a single form element"""
        try:
            # Get element attributes
            tag_name = await element.evaluate('el => el.tagName.toLowerCase()')
            element_type = await element.get_attribute('type') or 'text'
            name = await element.get_attribute('name') or ''
            id_attr = await element.get_attribute('id') or ''
            placeholder = await element.get_attribute('placeholder') or ''
            required = await element.get_attribute('required') is not None
            
            # Get label text
            label = await self._get_field_label(element)
            
            # Create selector
            if id_attr:
                selector = f'#{id_attr}'
            elif name:
                selector = f'[name="{name}"]'
            else:
                # Generate xpath selector as fallback
                selector = await element.evaluate('''
                    el => {
                        let path = [];
                        while (el.parentNode) {
                            let name = el.tagName.toLowerCase();
                            let parent = el.parentNode;
                            let index = Array.from(parent.children).indexOf(el) + 1;
                            path.unshift(name + ':nth-child(' + index + ')');
                            el = parent;
                            if (el.tagName.toLowerCase() === 'body') break;
                        }
                        return path.join(' > ');
                    }
                ''')
            
            return FormField(
                selector=selector,
                field_type=element_type,
                label=label,
                placeholder=placeholder,
                required=required
            )
            
        except Exception as e:
            logger.warning("Error analyzing form element", error=str(e))
            return None
    
    async def _get_field_label(self, element) -> str:
        """Get the label text for a form field"""
        try:
            # Try to find associated label
            id_attr = await element.get_attribute('id')
            if id_attr:
                label_elem = await element.evaluate(f'''
                    el => document.querySelector('label[for="{id_attr}"]')
                ''')
                if label_elem:
                    return await label_elem.inner_text()
            
            # Try to find parent label
            parent_label = await element.evaluate('''
                el => {
                    let parent = el.parentNode;
                    while (parent && parent.tagName.toLowerCase() !== 'label') {
                        parent = parent.parentNode;
                        if (parent.tagName.toLowerCase() === 'body') break;
                    }
                    return parent && parent.tagName.toLowerCase() === 'label' ? parent.innerText : '';
                }
            ''')
            
            if parent_label:
                return parent_label
            
            # Try to find preceding text
            preceding_text = await element.evaluate('''
                el => {
                    let prev = el.previousElementSibling;
                    if (prev && prev.innerText) return prev.innerText;
                    
                    let parent = el.parentNode;
                    if (parent && parent.innerText) {
                        let text = parent.innerText.split('\\n')[0];
                        return text.length < 100 ? text : '';
                    }
                    return '';
                }
            ''')
            
            return preceding_text or ''
            
        except:
            return ''
    
    async def fill_form(self, session_id: str, form_data: FormData) -> bool:
        """
        Fill form with provided data
        
        Args:
            session_id: Browser session ID
            form_data: Data to fill the form with
            
        Returns:
            True if form was filled successfully
        """
        try:
            # Detect form fields
            fields = await self.detect_form_fields(session_id)
            
            if not fields:
                logger.warning("No form fields detected", session_id=session_id)
                return False
            
            # Map data to fields
            field_mappings = self._map_data_to_fields(fields, form_data)
            
            # Fill each field
            filled_count = 0
            for field, value in field_mappings.items():
                try:
                    success = await self._fill_single_field(session_id, field, value)
                    if success:
                        filled_count += 1
                except Exception as e:
                    logger.warning("Failed to fill field", 
                                 field=field.selector, error=str(e))
                    continue
            
            logger.info("Form filling completed", 
                       session_id=session_id,
                       fields_filled=filled_count,
                       total_fields=len(fields))
            
            return filled_count > 0
            
        except Exception as e:
            logger.error("Form filling failed", session_id=session_id, error=str(e))
            return False
    
    def _map_data_to_fields(self, fields: List[FormField], form_data: FormData) -> Dict[FormField, str]:
        """Map form data to detected fields"""
        mappings = {}
        
        # Combine all data sources
        all_data = {
            **form_data.personal_info,
            **form_data.work_info,
            **form_data.preferences
        }
        
        for field in fields:
            # Get field identifier (name, id, label, placeholder)
            identifiers = [
                field.label.lower(),
                field.placeholder.lower(),
                field.selector.lower()
            ]
            
            # Find matching data
            value = self._find_matching_value(identifiers, all_data)
            
            if value:
                mappings[field] = value
            elif field.field_type == 'file':
                # Handle file uploads
                file_value = self._find_file_for_field(field, form_data.files)
                if file_value:
                    mappings[field] = file_value
        
        return mappings
    
    def _find_matching_value(self, identifiers: List[str], data: Dict[str, str]) -> Optional[str]:
        """Find matching value for field identifiers"""
        for field_type, patterns in self.field_patterns.items():
            for pattern in patterns:
                for identifier in identifiers:
                    if re.search(pattern, identifier, re.IGNORECASE):
                        return data.get(field_type)
        
        return None
    
    def _find_file_for_field(self, field: FormField, files: Dict[str, str]) -> Optional[str]:
        """Find appropriate file for file upload field"""
        identifiers = [field.label.lower(), field.placeholder.lower()]
        
        for identifier in identifiers:
            if any(pattern in identifier for pattern in ['resume', 'cv']):
                return files.get('resume')
            elif any(pattern in identifier for pattern in ['cover', 'letter']):
                return files.get('cover_letter')
        
        return None
    
    async def _fill_single_field(self, session_id: str, field: FormField, value: str) -> bool:
        """Fill a single form field"""
        try:
            page = await self.browser_engine.get_page(session_id)
            
            if field.field_type == 'file':
                # Handle file upload
                file_input = await page.query_selector(field.selector)
                if file_input and value:
                    await file_input.set_input_files(value)
                    await self.browser_engine.human_delay(500, 1000)
                    return True
            
            elif field.field_type == 'select':
                # Handle dropdown selection
                return await self._fill_select_field(session_id, field, value)
            
            elif field.field_type in ['radio', 'checkbox']:
                # Handle radio buttons and checkboxes
                return await self._fill_choice_field(session_id, field, value)
            
            else:
                # Handle text inputs
                await self.browser_engine.human_type(session_id, field.selector, value)
                await self.browser_engine.human_delay(200, 500)
                return True
            
        except Exception as e:
            logger.warning("Failed to fill single field", 
                         selector=field.selector, error=str(e))
            return False
    
    async def _fill_select_field(self, session_id: str, field: FormField, value: str) -> bool:
        """Fill a select dropdown field"""
        try:
            page = await self.browser_engine.get_page(session_id)
            
            # Get all options
            options = await page.query_selector_all(f'{field.selector} option')
            
            for option in options:
                option_text = await option.inner_text()
                option_value = await option.get_attribute('value')
                
                # Check if option matches our value
                if (value.lower() in option_text.lower() or 
                    value.lower() == option_value.lower()):
                    
                    await page.select_option(field.selector, option_value)
                    await self.browser_engine.human_delay(200, 500)
                    return True
            
            # Try smart matching for common fields
            return await self._smart_select_option(session_id, field, value)
            
        except Exception as e:
            logger.warning("Failed to fill select field", error=str(e))
            return False
    
    async def _smart_select_option(self, session_id: str, field: FormField, value: str) -> bool:
        """Smart option selection based on field type"""
        try:
            page = await self.browser_engine.get_page(session_id)
            
            # Determine field type from label/placeholder
            field_text = (field.label + ' ' + field.placeholder).lower()
            
            for field_type, value_mappings in self.dropdown_values.items():
                if any(keyword in field_text for keyword in field_type.split('_')):
                    # Find matching option
                    for option_category, option_keywords in value_mappings.items():
                        if value.lower() in option_keywords:
                            # Try to select this category
                            options = await page.query_selector_all(f'{field.selector} option')
                            
                            for option in options:
                                option_text = await option.inner_text()
                                if any(keyword in option_text.lower() for keyword in option_keywords):
                                    option_value = await option.get_attribute('value')
                                    await page.select_option(field.selector, option_value)
                                    return True
            
            return False
            
        except Exception as e:
            logger.warning("Smart select failed", error=str(e))
            return False
    
    async def _fill_choice_field(self, session_id: str, field: FormField, value: str) -> bool:
        """Fill radio button or checkbox field"""
        try:
            # For radio/checkbox, we need to find the specific option
            page = await self.browser_engine.get_page(session_id)
            
            # Look for radio buttons or checkboxes with similar names
            name = await page.evaluate(f'document.querySelector("{field.selector}").name')
            
            if name:
                choices = await page.query_selector_all(f'input[name="{name}"]')
                
                for choice in choices:
                    # Get associated label
                    choice_id = await choice.get_attribute('id')
                    if choice_id:
                        label_elem = await page.query_selector(f'label[for="{choice_id}"]')
                        if label_elem:
                            label_text = await label_elem.inner_text()
                            if value.lower() in label_text.lower():
                                await self.browser_engine.human_click(session_id, f'#{choice_id}')
                                return True
            
            return False
            
        except Exception as e:
            logger.warning("Failed to fill choice field", error=str(e))
            return False


if __name__ == "__main__":
    # Example usage
    print("Form Filler ready for use")

#!/usr/bin/env python3
"""
🔍 Debug CV Parser Issues
"""

import sys
import tempfile
from pathlib import Path
from docx import Document

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def create_test_resume():
    """Create a test resume"""
    doc = Document()
    
    # Add title
    title = doc.add_heading('Alex Johnson', 0)
    
    # Contact info
    contact = doc.add_paragraph('Email: alex.johnson@email.com | Phone: (555) 123-4567')
    
    # Professional Summary
    doc.add_heading('Professional Summary', level=1)
    summary = doc.add_paragraph('Experienced Full Stack Developer with 5+ years of expertise in Python and JavaScript.')
    
    # Work Experience
    doc.add_heading('Work Experience', level=1)
    job_title = doc.add_paragraph('Senior Full Stack Developer | TechCorp Inc. | Jan 2022 - Present')
    doc.add_paragraph('• Led development of microservices architecture', style='List Bullet')
    doc.add_paragraph('• Implemented CI/CD pipelines', style='List Bullet')
    
    # Skills
    doc.add_heading('Skills', level=1)
    doc.add_paragraph('Programming Languages: Python, JavaScript, TypeScript')
    doc.add_paragraph('Frontend: React, Vue.js, HTML5, CSS3')
    
    # Save to temporary file
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.docx')
    doc.save(temp_file.name)
    return temp_file.name

def debug_cv_parser():
    """Debug the CV parser"""
    print("🔍 Debugging CV Parser...")
    
    try:
        from apps.agent_resume import CVParser
        
        # Create test file
        resume_file = create_test_resume()
        print(f"✅ Created test file: {resume_file}")
        
        # Initialize parser
        parser = CVParser()
        print("✅ Parser initialized")
        
        # Try to parse
        try:
            parsed_resume = parser.parse_docx(resume_file)
            print("✅ Parsing successful!")
            
            print(f"Name: {parsed_resume.contact_info.name}")
            print(f"Email: {parsed_resume.contact_info.email}")
            print(f"Summary: {parsed_resume.summary[:100]}...")
            print(f"Experience count: {len(parsed_resume.experience)}")
            print(f"Skills: {list(parsed_resume.skills.keys())}")
            
        except Exception as e:
            print(f"❌ Parsing failed: {e}")
            import traceback
            traceback.print_exc()
        
    except Exception as e:
        print(f"❌ Import failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_cv_parser()

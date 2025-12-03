#!/usr/bin/env python3
"""
Python-based GMA (Garry's Mod Addon) file extractor
Based on GMA format specification
"""

import os
import struct
import json
from pathlib import Path

class GMAExtractor:
    def __init__(self):
        self.magic = b'GMAD'
    
    def is_gma_file(self, file_path):
        """Check if file is a valid GMA file"""
        try:
            with open(file_path, 'rb') as f:
                header = f.read(4)
                return header == self.magic
        except:
            return False
    
    def extract_gma(self, gma_path, output_dir):
        """Extract GMA file to output directory"""
        if not os.path.exists(gma_path):
            return False, "GMA file not found"
        
        if not self.is_gma_file(gma_path):
            return False, "Not a valid GMA file"
        
        try:
            os.makedirs(output_dir, exist_ok=True)
            
            with open(gma_path, 'rb') as f:
                # Read header
                magic = f.read(4)
                if magic != self.magic:
                    return False, "Invalid GMA magic number"
                
                version = struct.unpack('I', f.read(4))[0]
                steamid = struct.unpack('Q', f.read(8))[0]
                timestamp = struct.unpack('Q', f.read(8))[0]
                
                # Read title (null-terminated string)
                title = self._read_null_string(f)
                
                # Read description (null-terminated string)
                description = self._read_null_string(f)
                
                # Read author (null-terminated string)
                author = self._read_null_string(f)
                
                # Read addon version
                addon_version = struct.unpack('I', f.read(4))[0]
                
                # Read file count
                file_count = struct.unpack('I', f.read(4))[0]
                
                # Save addon info
                addon_info = {
                    'title': title,
                    'description': description,
                    'author': author,
                    'steamid': steamid,
                    'version': addon_version,
                    'timestamp': timestamp,
                    'file_count': file_count
                }
                
                with open(os.path.join(output_dir, 'addon_info.json'), 'w') as info_file:
                    json.dump(addon_info, info_file, indent=2)
                
                # Read file entries
                file_entries = []
                for i in range(file_count):
                    file_number = struct.unpack('I', f.read(4))[0]
                    file_path_str = self._read_null_string(f)
                    file_size = struct.unpack('I', f.read(4))[0]
                    file_crc = struct.unpack('I', f.read(4))[0]
                    
                    file_entries.append({
                        'number': file_number,
                        'path': file_path_str,
                        'size': file_size,
                        'crc': file_crc
                    })
                
                # Skip to file content (4 bytes for content size)
                content_size = struct.unpack('I', f.read(4))[0]
                
                # Extract files
                extracted_files = []
                for entry in file_entries:
                    file_data = f.read(entry['size'])
                    
                    # Create file path
                    file_output_path = os.path.join(output_dir, entry['path'])
                    file_output_dir = os.path.dirname(file_output_path)
                    
                    # Create directories if needed
                    os.makedirs(file_output_dir, exist_ok=True)
                    
                    # Write file
                    with open(file_output_path, 'wb') as out_file:
                        out_file.write(file_data)
                    
                    extracted_files.append(entry['path'])
                
                return True, {
                    'addon_info': addon_info,
                    'extracted_files': extracted_files,
                    'total_files': len(extracted_files)
                }
                
        except Exception as e:
            return False, f"Extraction failed: {str(e)}"
    
    def _read_null_string(self, f):
        """Read null-terminated string from file"""
        chars = []
        while True:
            char = f.read(1)
            if char == b'\x00':
                break
            chars.append(char)
        return b''.join(chars).decode('utf-8', errors='ignore')

# Test function
def test_extractor():
    extractor = GMAExtractor()
    print("GMA Extractor initialized successfully")
    return extractor

if __name__ == "__main__":
    test_extractor()
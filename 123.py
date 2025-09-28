import requests
import json
import os
import time
from typing import Dict, Set, Any
from datetime import datetime

class GraphQLIntrospector:
    def __init__(self, endpoint: str, headers: Dict[str, str]):
        self.endpoint = endpoint
        self.headers = headers
        self.type_cache = {}  # Cache to avoid duplicate requests
        self.processed_types = set()  # Track processed types to avoid infinite recursion
        self.request_count = 0
        self.start_time = time.time()
        
        # Create folders
        self.create_folders()
    
    def create_folders(self):
        """Create Query and Mutation folders"""
        folders = ['Query', 'Mutation', 'Subscription']
        for folder in folders:
            if not os.path.exists(folder):
                os.makedirs(folder)
                print(f"📁 Created folder: {folder}")
    
    def graphql_query(self, query: str, variables: Dict = None) -> Dict:
        """Execute a GraphQL query with progress tracking"""
        request_start_time = time.time()
        self.request_count += 1
        elapsed_time = time.time() - self.start_time
        
        # Calculate RPS more accurately
        if elapsed_time > 0:
            rps = self.request_count / elapsed_time
        else:
            rps = 0.0
        
        print(f"🌐 Request #{self.request_count} | {rps:.2f} req/s | Elapsed: {elapsed_time:.2f}s")
        
        payload = {"query": query}
        if variables:
            payload["variables"] = variables
        
        # Add small delay to see more realistic RPS
        time.sleep(0.1)  # 100ms delay between requests (optional)
        
        response = requests.post(self.endpoint, json=payload, headers=self.headers)
        
        # Show request timing
        request_time = time.time() - request_start_time
        print(f"   └─ Request completed in {request_time:.3f}s")
        
        response.raise_for_status()
        return response.json()
    
    def unwrap_type(self, type_dict: Dict) -> str:
        """Recursively unwrap NON_NULL and LIST types"""
        if not type_dict:
            return None
            
        kind = type_dict.get("kind")
        name = type_dict.get("name")
        of_type = type_dict.get("ofType")
        
        if kind in ["NON_NULL", "LIST"] and of_type:
            return self.unwrap_type(of_type)
        return name
    
    def is_required(self, type_dict: Dict) -> bool:
        """Check if a field is required (NON_NULL)"""
        return type_dict.get("kind") == "NON_NULL"
    
    def is_scalar_type(self, type_name: str) -> bool:
        """Check if type is a scalar type"""
        return type_name in ["Int", "Float", "String", "Boolean", "ID", "DateTime", "Date", "Time", "JSON"]
    
    def get_main_schema(self) -> Dict:
        """Get the main schema with all operations"""
        print("📋 Getting main schema structure...")
        query = """
        query ComprehensiveIntrospection {
          __schema {
            queryType {
              name
              fields {
                name
                description
                args {
                  name
                  description
                  type {
                    kind
                    name
                    ofType {
                      kind
                      name
                      ofType {
                        kind
                        name
                        ofType {
                          kind
                          name
                        }
                      }
                    }
                  }
                  defaultValue
                }
                type {
                  kind
                  name
                  ofType {
                    kind
                    name
                    ofType {
                      kind
                      name
                      ofType {
                        kind
                        name
                      }
                    }
                  }
                }
                isDeprecated
                deprecationReason
              }
            }
            mutationType {
              name
              fields {
                name
                description
                args {
                  name
                  description
                  type {
                    kind
                    name
                    ofType {
                      kind
                      name
                      ofType {
                        kind
                        name
                        ofType {
                          kind
                          name
                        }
                      }
                    }
                  }
                  defaultValue
                }
                type {
                  kind
                  name
                  ofType {
                    kind
                    name
                    ofType {
                      kind
                      name
                      ofType {
                        kind
                        name
                      }
                    }
                  }
                }
                isDeprecated
                deprecationReason
              }
            }
            subscriptionType {
              name
              fields {
                name
                description
                args {
                  name
                  description
                  type {
                    kind
                    name
                    ofType {
                      kind
                      name
                      ofType {
                        kind
                        name
                        ofType {
                          kind
                          name
                        }
                      }
                    }
                  }
                  defaultValue
                }
                type {
                  kind
                  name
                  ofType {
                    kind
                    name
                    ofType {
                      kind
                      name
                      ofType {
                        kind
                        name
                      }
                    }
                  }
                }
                isDeprecated
                deprecationReason
              }
            }
          }
        }
        """
        return self.graphql_query(query)
    
    def get_type_details(self, type_name: str) -> Dict:
        """Get detailed information about a specific type"""
        if type_name in self.type_cache:
            return self.type_cache[type_name]
        
        if self.is_scalar_type(type_name) or type_name in self.processed_types:
            return None
        
        self.processed_types.add(type_name)
        
        print(f"🔍 Introspecting type: {type_name}")
        
        query = """
        query GetTypeDetails($typeName: String!) {
          __type(name: $typeName) {
            name
            kind
            description
            fields {
              name
              description
              type {
                kind
                name
                ofType {
                  kind
                  name
                  ofType {
                    kind
                    name
                    ofType {
                      kind
                      name
                    }
                  }
                }
              }
            }
            inputFields {
              name
              description
              type {
                kind
                name
                ofType {
                  kind
                  name
                  ofType {
                    kind
                    name
                    ofType {
                      kind
                      name
                    }
                  }
                }
              }
            }
            enumValues {
              name
              description
              isDeprecated
              deprecationReason
            }
          }
        }
        """
        
        try:
            result = self.graphql_query(query, {"typeName": type_name})
            type_info = result["data"]["__type"]
            self.type_cache[type_name] = type_info
            return type_info
        except Exception as e:
            print(f"⚠️  Warning: Could not introspect type {type_name}: {e}")
            return None
    
    def collect_all_types(self, schema_data: Dict) -> Set[str]:
        """Collect all type names from the schema"""
        types_to_introspect = set()
        
        def extract_types_from_fields(fields):
            if not fields:
                return
            for field in fields:
                # Extract from args
                if field.get("args"):
                    for arg in field["args"]:
                        type_name = self.unwrap_type(arg["type"])
                        if type_name and not self.is_scalar_type(type_name):
                            types_to_introspect.add(type_name)
                
                # Extract from return type
                return_type = self.unwrap_type(field["type"])
                if return_type and not self.is_scalar_type(return_type):
                    types_to_introspect.add(return_type)
        
        schema = schema_data["data"]["__schema"]
        
        # Extract from queries
        if schema.get("queryType") and schema["queryType"].get("fields"):
            extract_types_from_fields(schema["queryType"]["fields"])
        
        # Extract from mutations
        if schema.get("mutationType") and schema["mutationType"].get("fields"):
            extract_types_from_fields(schema["mutationType"]["fields"])
        
        # Extract from subscriptions
        if schema.get("subscriptionType") and schema["subscriptionType"].get("fields"):
            extract_types_from_fields(schema["subscriptionType"]["fields"])
        
        return types_to_introspect
    
    def introspect_nested_types(self, type_info: Dict) -> Dict:
        """Recursively introspect nested types"""
        if not type_info:
            return {}
        
        nested_types = set()
        
        # Collect nested types from fields
        if type_info.get("fields"):
            for field in type_info["fields"]:
                nested_type = self.unwrap_type(field["type"])
                if nested_type and not self.is_scalar_type(nested_type):
                    nested_types.add(nested_type)
        
        # Collect nested types from inputFields
        if type_info.get("inputFields"):
            for field in type_info["inputFields"]:
                nested_type = self.unwrap_type(field["type"])
                if nested_type and not self.is_scalar_type(nested_type):
                    nested_types.add(nested_type)
        
        # Introspect nested types
        for nested_type in nested_types:
            if nested_type not in self.processed_types:
                self.get_type_details(nested_type)
    
    def format_type_details(self, type_info: Dict) -> Dict:
        """Format type details for better readability"""
        if not type_info:
            return {}
        
        formatted = {
            "name": type_info.get("name"),
            "kind": type_info.get("kind"),
            "description": type_info.get("description")
        }
        
        # Format fields for OBJECT types
        if type_info.get("fields") and isinstance(type_info["fields"], list):
            formatted["fields"] = {}
            for field in type_info["fields"]:
                if isinstance(field, dict) and "name" in field and "type" in field:
                    field_type = self.unwrap_type(field["type"])
                    formatted["fields"][field["name"]] = {
                        "type": field_type,
                        "description": field.get("description")
                    }
        
        # Format inputFields for INPUT_OBJECT types
        if type_info.get("inputFields") and isinstance(type_info["inputFields"], list):
            formatted["input_fields"] = {}
            for field in type_info["inputFields"]:
                if isinstance(field, dict) and "name" in field and "type" in field:
                    field_type = self.unwrap_type(field["type"])
                    formatted["input_fields"][field["name"]] = {
                        "type": field_type,
                        "required": self.is_required(field["type"]),
                        "description": field.get("description")
                    }
        
        # Format enumValues for ENUM types
        if type_info.get("enumValues") and isinstance(type_info["enumValues"], list):
            formatted["enum_values"] = [
                {
                    "name": enum_val["name"],
                    "description": enum_val.get("description")
                }
                for enum_val in type_info["enumValues"]
                if isinstance(enum_val, dict) and "name" in enum_val
            ]
        
        return formatted
    
    def create_operation_file(self, operation_data: Dict, operation_type: str):
        """Create individual text files for each operation"""
        operation_name = operation_data["name"]
        folder_name = operation_type.capitalize()
        
        # Create filename (sanitize for filesystem)
        filename = f"{operation_name}.txt"
        filepath = os.path.join(folder_name, filename)
        
        # Build content
        content = []
        content.append("="*80)
        content.append(f"{operation_type.upper()}: {operation_name}")
        content.append("="*80)
        content.append(f"Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        content.append("")
        
        if operation_data.get("description"):
            content.append(f"Description: {operation_data['description']}")
            content.append("")
        
        # Add deprecation warning if applicable
        if operation_data.get("isDeprecated"):
            content.append("⚠️  DEPRECATED")
            if operation_data.get("deprecationReason"):
                content.append(f"Reason: {operation_data['deprecationReason']}")
            content.append("")
        
        # Arguments section
        content.append("ARGUMENTS:")
        content.append("-" * 40)
        if operation_data.get("args"):
            for arg in operation_data["args"]:
                required_text = "REQUIRED" if arg.get("required") else "optional"
                content.append(f"• {arg['name']} ({arg['unwrapped_type']}) - {required_text}")
                
                if arg.get("description"):
                    content.append(f"  Description: {arg['description']}")
                
                if arg.get("defaultValue"):
                    content.append(f"  Default: {arg['defaultValue']}")
                
                # Show input field details
                if arg.get("type_details", {}).get("input_fields"):
                    content.append(f"  Input Fields:")
                    for field_name, field_info in arg["type_details"]["input_fields"].items():
                        req_text = "required" if field_info["required"] else "optional"
                        content.append(f"    └─ {field_name}: {field_info['type']} ({req_text})")
                        if field_info.get("description"):
                            content.append(f"       {field_info['description']}")
                
                content.append("")
        else:
            content.append("No arguments")
            content.append("")
        
        # Return type section
        content.append("RETURN TYPE:")
        content.append("-" * 40)
        content.append(f"Type: {operation_data.get('unwrapped_return_type', 'Unknown')}")
        
        # Show return field details with nested structures
        if operation_data.get("return_type_details", {}).get("fields"):
            content.append("Fields:")
            for field_name, field_info in operation_data["return_type_details"]["fields"].items():
                content.append(f"  • {field_name}: {field_info['type']}")
                if field_info.get("description"):
                    content.append(f"    {field_info['description']}")
                
                # Show nested fields if this field is a complex type
                nested_type = field_info['type']
                if nested_type in self.type_cache and not self.is_scalar_type(nested_type):
                    nested_info = self.type_cache[nested_type]
                    if nested_info and nested_info.get("fields") and isinstance(nested_info["fields"], list):
                        content.append(f"    Subfields:")
                        for sub_field in nested_info["fields"]:
                            if isinstance(sub_field, dict) and "name" in sub_field and "type" in sub_field:
                                sub_type = self.unwrap_type(sub_field["type"])
                                content.append(f"      └─ {sub_field['name']}: {sub_type}")
                                
                                # Show one more level of nesting for complex sub-types
                                if sub_type in self.type_cache and not self.is_scalar_type(sub_type):
                                    sub_nested_info = self.type_cache[sub_type]
                                    if sub_nested_info and sub_nested_info.get("fields") and isinstance(sub_nested_info["fields"], list):
                                        for sub_sub_field in sub_nested_info["fields"]:
                                            if isinstance(sub_sub_field, dict) and "name" in sub_sub_field and "type" in sub_sub_field:
                                                sub_sub_type = self.unwrap_type(sub_sub_field["type"])
                                                content.append(f"          ├─ {sub_sub_field['name']}: {sub_sub_type}")
                    
                    # DEBUG: Show what's actually in the cache for this type
                    elif nested_type in self.type_cache:
                        content.append(f"    DEBUG: Type {nested_type} found in cache but no fields!")
                        content.append(f"    DEBUG: Cache content: {self.type_cache[nested_type]}")
                    else:
                        content.append(f"    DEBUG: Type {nested_type} not found in cache!")
                        content.append(f"    DEBUG: Available types: {list(self.type_cache.keys())[:5]}...")
        content.append("")
        
        # GraphQL Example
        content.append("GRAPHQL EXAMPLE:")
        content.append("-" * 40)
        content.append(f"{operation_type} {{")
        
        # Build example with args
        if operation_data.get("args"):
            arg_examples = []
            for arg in operation_data["args"]:
                if arg.get("type_details", {}).get("input_fields"):
                    # Show input object structure
                    inner_fields = []
                    for field_name, field_info in arg["type_details"]["input_fields"].items():
                        if field_info["required"]:
                            if field_info["type"] == "String":
                                inner_fields.append(f'{field_name}: "example_value"')
                            elif field_info["type"] in ["Int", "Float"]:
                                inner_fields.append(f'{field_name}: 123')
                            elif field_info["type"] == "Boolean":
                                inner_fields.append(f'{field_name}: true')
                            else:
                                inner_fields.append(f'{field_name}: "..."')
                    
                    if inner_fields:
                        arg_examples.append(f'{arg["name"]}: {{ {", ".join(inner_fields)} }}')
                else:
                    # Simple argument
                    if arg["unwrapped_type"] == "String":
                        arg_examples.append(f'{arg["name"]}: "example"')
                    elif arg["unwrapped_type"] in ["Int", "Float"]:
                        arg_examples.append(f'{arg["name"]}: 123')
                    elif arg["unwrapped_type"] == "Boolean":
                        arg_examples.append(f'{arg["name"]}: true')
                    else:
                        arg_examples.append(f'{arg["name"]}: "..."')
            
            content.append(f'  {operation_name}({", ".join(arg_examples)}) {{')
        else:
            content.append(f'  {operation_name} {{')
        
        # Add return fields example with nested fields
        if operation_data.get("return_type_details", {}).get("fields"):
            field_names = list(operation_data["return_type_details"]["fields"].keys())
            for field_name in field_names:  # Show ALL fields, not just first 3
                content.append(f'    {field_name}')
                
                # If field is complex type, show some subfields
                field_info = operation_data["return_type_details"]["fields"][field_name]
                nested_type = field_info['type']
                if nested_type in self.type_cache:
                    nested_info = self.type_cache[nested_type]
                    if nested_info and nested_info.get("fields") and isinstance(nested_info["fields"], list):
                        for sub_field in nested_info["fields"][:5]:  # Show first 5 subfields in example
                            if isinstance(sub_field, dict) and "name" in sub_field:
                                content.append(f'      {sub_field["name"]}')
                        if len(nested_info["fields"]) > 5:
                            content.append(f'      # ... {len(nested_info["fields"]) - 5} more subfields available')
        else:
            content.append('    # Add fields you want to retrieve')
        
        content.append('  }')
        content.append('}')
        content.append("")
        
        # Type details section
        if operation_data.get("return_type_details") or any(arg.get("type_details") for arg in operation_data.get("args", [])):
            content.append("TYPE DEFINITIONS:")
            content.append("-" * 40)
            
            # Show input types
            for arg in operation_data.get("args", []):
                if arg.get("type_details"):
                    type_details = arg["type_details"]
                    content.append(f"Input Type: {type_details['name']}")
                    if type_details.get("description"):
                        content.append(f"  {type_details['description']}")
                    
                    if type_details.get("input_fields"):
                        for field_name, field_info in type_details["input_fields"].items():
                            req_text = "!" if field_info["required"] else ""
                            content.append(f"  {field_name}: {field_info['type']}{req_text}")
                    content.append("")
            
            # Show return type details
            if operation_data.get("return_type_details"):
                return_details = operation_data["return_type_details"]
                content.append(f"Return Type: {return_details['name']}")
                if return_details.get("description"):
                    content.append(f"  {return_details['description']}")
                
                if return_details.get("fields"):
                    for field_name, field_info in return_details["fields"].items():
                        content.append(f"  {field_name}: {field_info['type']}")
        
        # Write to file
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('\n'.join(content))
        
        print(f"📄 Created: {filepath}")
    
    def process_operation_fields(self, fields, operation_type: str):
        """Process and enrich operation fields with detailed type information"""
        if not fields:
            return []
        
        processed_fields = []
        total_operations = len(fields)
        
        for idx, field in enumerate(fields, 1):
            print(f"📝 [{idx}/{total_operations}] Processing {operation_type}: {field['name']}")
            
            processed_field = field.copy()
            
            # Process arguments
            if field.get("args"):
                processed_args = []
                for arg in field["args"]:
                    processed_arg = arg.copy()
                    type_name = self.unwrap_type(arg["type"])
                    processed_arg["required"] = self.is_required(arg["type"])
                    processed_arg["unwrapped_type"] = type_name
                    
                    # Get detailed type info if it's a complex type
                    if type_name and not self.is_scalar_type(type_name):
                        type_details = self.get_type_details(type_name)
                        if type_details:
                            processed_arg["type_details"] = self.format_type_details(type_details)
                            # Introspect nested types
                            self.introspect_nested_types(type_details)
                    
                    processed_args.append(processed_arg)
                processed_field["args"] = processed_args
            
            # Process return type
            return_type = self.unwrap_type(field["type"])
            processed_field["unwrapped_return_type"] = return_type
            
            if return_type and not self.is_scalar_type(return_type):
                type_details = self.get_type_details(return_type)
                if type_details:
                    processed_field["return_type_details"] = self.format_type_details(type_details)
                    # Introspect nested types
                    self.introspect_nested_types(type_details)
            
            # Create individual file for this operation
            self.create_operation_file(processed_field, operation_type)
            
            processed_fields.append(processed_field)
        
        return processed_fields
    
    def introspect_complete_schema(self) -> Dict:
        """Main method to introspect the complete schema"""
        print("🚀 Starting complete schema introspection...")
        print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*80)
        
        # Step 1: Get main schema
        main_schema = self.get_main_schema()
        
        # Step 2: Collect all type names
        print("🔎 Collecting all type names...")
        all_types = self.collect_all_types(main_schema)
        print(f"📊 Found {len(all_types)} types to introspect")
        print("="*80)
        
        # Step 3: Process and create files
        schema = main_schema["data"]["__schema"]
        result = {}
        
        if schema.get("queryType") and schema["queryType"].get("fields"):
            print("📋 Processing Queries...")
            result["queries"] = self.process_operation_fields(schema["queryType"]["fields"], "query")
            print(f"✅ Created {len(result['queries'])} query files")
            print("="*40)
        
        if schema.get("mutationType") and schema["mutationType"].get("fields"):
            print("🔧 Processing Mutations...")
            result["mutations"] = self.process_operation_fields(schema["mutationType"]["fields"], "mutation")
            print(f"✅ Created {len(result['mutations'])} mutation files")
            print("="*40)
        
        if schema.get("subscriptionType") and schema["subscriptionType"].get("fields"):
            print("📡 Processing Subscriptions...")
            result["subscriptions"] = self.process_operation_fields(schema["subscriptionType"]["fields"], "subscription")
            print(f"✅ Created {len(result['subscriptions'])} subscription files")
            print("="*40)
        
        # Add type details to result
        result["types"] = self.type_cache
        
        # Final statistics
        elapsed_time = time.time() - self.start_time
        final_rps = self.request_count / max(elapsed_time, 0.01)
        
        print("🎉 Schema introspection complete!")
        print("="*80)
        print(f"📈 FINAL STATISTICS:")
        print(f"   • Total requests: {self.request_count}")
        print(f"   • Total time: {elapsed_time:.1f} seconds")
        print(f"   • Average RPS: {final_rps:.2f} requests/second")
        print(f"   • Types processed: {len(self.type_cache)}")
        print(f"   • Query files: {len(result.get('queries', []))}")
        print(f"   • Mutation files: {len(result.get('mutations', []))}")
        print(f"   • Subscription files: {len(result.get('subscriptions', []))}")
        print("="*80)
        
        return result

# Usage
def main():
    # Configuration
    GRAPHQL_ENDPOINT = "https://your-graphql-api.com/graphql"  # ← Change this to your endpoint
    HEADERS = {
        "Content-Type": "application/json",
        "Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."  # ← Put your real token here
    }
    
    # Create introspector
    introspector = GraphQLIntrospector(GRAPHQL_ENDPOINT, HEADERS)
    
    try:
        # Run complete introspection
        complete_schema = introspector.introspect_complete_schema()
        
        # Save complete schema to JSON
        with open('complete_schema.json', 'w') as f:
            json.dump(complete_schema, f, indent=2)
        
        print(f"💾 Complete schema also saved to 'complete_schema.json'")
    
    except Exception as e:
        print(f"❌ Error during introspection: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
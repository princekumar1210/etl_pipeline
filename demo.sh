#!/bin/bash
# ETL Pipeline - Demo Script
# This script demonstrates all major features of the ETL system

set -e

echo "=========================================="
echo "ETL Pipeline - Interactive Demo"
echo "=========================================="
echo ""

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

API_URL="http://localhost:8000"

# Function to print section headers
print_section() {
    echo ""
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
}

# Function to execute and display curl result
demo_curl() {
    local description=$1
    local url=$2
    
    echo -e "${YELLOW}$description${NC}"
    echo "Request: curl \"$url\""
    echo ""
    
    curl -s "$url" | python -m json.tool 2>/dev/null || echo "Error executing request"
    echo ""
}

# Check if API is running
check_api() {
    if ! curl -s "$API_URL/health" > /dev/null 2>&1; then
        echo -e "${YELLOW}Error: API not running at $API_URL${NC}"
        echo "Start services with: make up"
        exit 1
    fi
}

# Main demo
main() {
    check_api
    
    print_section "1. HEALTH CHECK - System Status"
    demo_curl "Checking system health..." "$API_URL/health"
    
    print_section "2. BASIC DATA QUERY - Get First 5 Records"
    demo_curl "Fetching first 5 records..." "$API_URL/data?page_size=5"
    
    print_section "3. PAGINATION - Get Page 2 with 3 Records Per Page"
    demo_curl "Getting page 2..." "$API_URL/data?page=2&page_size=3"
    
    print_section "4. FILTER BY COUNTRY - Get Only USA Records"
    demo_curl "Filtering by country=USA..." "$API_URL/data?country=USA&page_size=10"
    
    print_section "5. FILTER BY CITY - Get Only New York Records"
    demo_curl "Filtering by city=New York..." "$API_URL/data?city=New%20York"
    
    print_section "6. FULL-TEXT SEARCH - Search for 'john'"
    demo_curl "Searching for 'john'..." "$API_URL/data?search=john"
    
    print_section "7. SORTING - Sort by Name Ascending"
    demo_curl "Sorting by name (ascending)..." "$API_URL/data?sort_by=name&sort_order=asc&page_size=10"
    
    print_section "8. SORTING - Sort by Updated Date Descending"
    demo_curl "Sorting by updated_at (descending)..." "$API_URL/data?sort_by=updated_at&sort_order=desc&page_size=5"
    
    print_section "9. COMBINED FILTERS - Multiple Conditions"
    demo_curl "Multiple filters (country + sort)..." "$API_URL/data?country=USA&sort_by=name&sort_order=asc&page_size=5"
    
    print_section "10. EMAIL FILTER - Search by Email"
    demo_curl "Filtering by email pattern..." "$API_URL/data?email=john"
    
    print_section "11. SOURCE FILTER - Get Only API Records"
    demo_curl "Filtering by source_type=api..." "$API_URL/data?source_type=api&page_size=10"
    
    print_section "12. SOURCE FILTER - Get Only CSV Records"
    demo_curl "Filtering by source_type=csv..." "$API_URL/data?source_type=csv&page_size=10"
    
    print_section "13. STATISTICS - Get Data Aggregates"
    demo_curl "Getting statistics..." "$API_URL/stats"
    
    print_section "14. PAGINATION INFO - Check Total Count"
    demo_curl "Getting pagination metadata..." "$API_URL/data?page_size=1"
    
    echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${GREEN}✓ Demo completed successfully!${NC}"
    echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    echo "Try these next:"
    echo "  • Open API documentation: make api-docs"
    echo "  • Run test suite: make test"
    echo "  • View logs: make logs"
    echo "  • Check system status: make health"
    echo ""
}

main

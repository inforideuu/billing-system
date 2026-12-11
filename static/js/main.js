// Sidebar Toggle Logic
document.addEventListener('DOMContentLoaded', () => {
    const sidebar = document.getElementById('sidebar');
    const openBtn = document.getElementById('openSidebar');
    const closeBtn = document.getElementById('closeSidebar');

    if (openBtn && sidebar) {
        openBtn.addEventListener('click', () => {
            sidebar.classList.remove('-translate-x-full');
        });
    }

    if (closeBtn && sidebar) {
        closeBtn.addEventListener('click', () => {
            sidebar.classList.add('-translate-x-full');
        });
    }

    // Preserve sidebar menu scroll position across page navigation & refreshes
    const sidebarNav = document.getElementById('sidebarNav');
    if (sidebarNav) {
        try {
            const savedScroll = sessionStorage.getItem('sidebarScrollTop');
            if (savedScroll !== null) {
                sidebarNav.scrollTop = parseInt(savedScroll, 10) || 0;
            }
            const saveSidebarScroll = () => {
                sessionStorage.setItem('sidebarScrollTop', String(sidebarNav.scrollTop));
            };
            sidebarNav.addEventListener('scroll', saveSidebarScroll, { passive: true });
            sidebarNav.querySelectorAll('.nav-item').forEach((item) => {
                item.addEventListener('click', saveSidebarScroll);
            });
            window.addEventListener('beforeunload', saveSidebarScroll);
        } catch (e) {}
    }
});

// Notification Bell Click Handler
const notificationBell = document.getElementById('notificationBell');
if (notificationBell) {
    notificationBell.addEventListener('click', () => {
        console.log('Notification bell clicked');
        const badge = notificationBell.querySelector('span');
        const count = badge ? badge.textContent.trim() : '0';
        const plural = count === '1' ? '' : 's';
        showToast(`You have ${count} new notification${plural}`, 'info');
    });
}

// Toast Notification System
function showToast(message, type = 'success') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    const bgColor = type === 'success' ? 'bg-green-500' : (type === 'error' ? 'bg-red-500' : 'bg-blue-500');
    const icon = type === 'success' ? 'fa-check-circle' : (type === 'error' ? 'fa-exclamation-circle' : 'fa-info-circle');

    toast.className = `toast glass-panel ${bgColor} text-white px-4 py-3 rounded-lg shadow-lg flex items-center min-w-[250px]`;
    toast.innerHTML = `
        <i class="fas ${icon} mr-3 text-xl"></i>
        <span class="font-medium">${message}</span>
    `;

    container.appendChild(toast);

    // Animate in
    setTimeout(() => {
        toast.classList.add('show');
    }, 10);

    // Remove after 3 seconds
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => {
            toast.remove();
        }, 300); // Wait for transition
    }, 3000);
}

// Global Password Visibility Toggle
function togglePasswordVisibility(inputId, btn) {
    const input = typeof inputId === 'string' ? document.getElementById(inputId) : inputId;
    if (!input) return;
    const isPassword = input.type === 'password';
    input.type = isPassword ? 'text' : 'password';

    const icon = btn ? btn.querySelector('i') : null;
    if (icon) {
        if (isPassword) {
            icon.classList.remove('fa-eye');
            icon.classList.add('fa-eye-slash');
        } else {
            icon.classList.remove('fa-eye-slash');
            icon.classList.add('fa-eye');
        }
    }
}

// Multi-language Dictionary (English / Tamil)
// Sorted by length descending automatically inside translateDOM
const translations = {
    'EN': {
        // Base / Sidebar / Navbar
        'Zenelait Infotech Billing System': 'Zenelait Infotech Billing System',
        'Zenelait Infotech': 'Zenelait Infotech',
        'Overview': 'Overview',
        'Console': 'Console',
        'Dashboard': 'Dashboard',
        'Billing (POS)': 'Billing (POS)',
        'Catalog': 'Catalog',
        'Offers': 'Offers',
        'Customers': 'Customers',
        'Staff': 'Staff',
        'Ledger': 'Ledger',
        'Analytics': 'Analytics',
        'P&L / Tax': 'P&L / Tax',
        'EN': 'EN',
        'Logout': 'Logout',
        'Good day,': 'Good day,',
        'Admin User': 'Admin User',
        'Staff Management': 'Staff Management',
        'New Staff Onboarding': 'New Staff Onboarding',
        'Super Admin Command Center': 'Super Admin Command Center',
        'Products & Services': 'Products & Services',
        'Tax & Profit Reporter': 'Tax & Profit Reporter',
        'Periodical Analytics': 'Periodical Analytics',
        'Purchase & Sales Tracking': 'Purchase & Sales Tracking',
        'Point of Sale (POS)': 'Point of Sale (POS)',
        'Tax Invoice': 'Tax Invoice',
        'Festival Offer Management': 'Festival Offer Management',
        'Customer Management': 'Customer Management',

        // Login Page
        'Return Home': 'Return Home',
        'Unlock Secure ': 'Unlock Secure ',
        'Console Access.': 'Console Access.',
        'Unlock Secure Console Access.': 'Unlock Secure Console Access.',
        'Seamlessly manage point-of-sale invoicing, complete statutory ledger audit files, and monitor multi-agent performance metrics.': 'Seamlessly manage point-of-sale invoicing, complete statutory ledger audit files, and monitor multi-agent performance metrics.',
        'Operator Sign-In': 'Operator Sign-In',
        'Console Authentication Core v3.0': 'Console Authentication Core v3.0',
        'Access Identity': 'Access Identity',
        'Operator Username': 'Operator Username',
        'Security Key': 'Security Key',
        'Reset Path': 'Reset Path',
        'SSL Encrypted Client-Session Node': 'SSL Encrypted Client-Session Node',
        'Initialize Connection': 'Initialize Connection',

        // POS
        'Search catalog by name...': 'Search catalog by name...',
        'Scan/Type Barcode/SKU...': 'Scan/Type Barcode/SKU...',
        'Open Camera Scan': 'Open Camera Scan',
        'Scan Product Barcode / QR': 'Scan Product Barcode / QR',
        'Add to Cart': 'Add to Cart',
        'Cart is empty': 'Cart is empty',
        'Current Invoice': 'Current Invoice',
        'Clear': 'Clear',
        'Customer Name': 'Customer Name',
        'Phone Number': 'Phone Number',
        'Email': 'Email',
        'GSTIN (B2B Only)': 'GSTIN (B2B Only)',
        'Subtotal:': 'Subtotal:',
        'CGST (Central @ 50%):': 'CGST (Central @ 50%):',
        'SGST (State @ 50%):': 'SGST (State @ 50%):',
        'Total GST Tax:': 'Total GST Tax:',
        'Festival Discount:': 'Festival Discount:',
        'Total Amount:': 'Total Amount:',
        'Send Invoice via WhatsApp': 'Send Invoice via WhatsApp',
        'Cash': 'Cash',
        'UPI/Card': 'UPI/Card',

        // Customer Page & Forms
        'All Customers': 'All Customers',
        'Add Customer': 'Add Customer',
        'Customer Name *': 'Customer Name *',
        'Phone Number': 'Phone Number',
        'GSTIN (Tax ID)': 'GSTIN (Tax ID)',
        'Email Address': 'Email Address',
        'Save Customer': 'Save Customer',
        'Delete Customer': 'Delete Customer',
        'Are you sure you want to delete': 'Are you sure you want to delete',
        'This operation is permanent.': 'This operation is permanent.',
        'Cancel': 'Cancel',
        'Delete': 'Delete',
        'Edit': 'Edit',

        // Inventory / Catalog Page
        'Search items...': 'Search items...',
        'Export': 'Export',
        'Add Item': 'Add Item',
        'Item Type': 'Item Type',
        'Name / Description': 'Name / Description',
        'Price (₹)': 'Price (₹)',
        'HSN/SAC Code': 'HSN/SAC Code',
        'GST Rate (%)': 'GST Rate (%)',
        'Initial Stock': 'Initial Stock',
        'Product Image (Optional)': 'Product Image (Optional)',
        'Save Item': 'Save Item',
        'Edit Product / Service': 'Edit Product / Service',
        'Update Item Details': 'Update Item Details',
        'Delete Confirmation': 'Delete Confirmation',
        'Are you absolutely sure you want to delete': 'Are you absolutely sure you want to delete',
        'This operation cannot be undone.': 'This operation cannot be undone.',
        'Confirm Delete': 'Confirm Delete',
        'Physical Product': 'Physical Product',
        'Service / Labor': 'Service / Labor',
        'Service': 'Service',
        'Product': 'Product',
        'In Stock': 'In Stock',
        'Low Stock': 'Low Stock',
        'Out of Stock': 'Out of Stock',
        'Active': 'Active',
        'Inactive': 'Inactive',
        'Type': 'Type',
        'HSN/SAC': 'HSN/SAC',
        'Price': 'Price',
        'Stock': 'Stock',
        'Status': 'Status',
        'Actions': 'Actions',

        // Dashboard
        'Live System Operational': 'Live System Operational',
        'Here is a quick breakdown of your business performance for': 'Here is a quick breakdown of your business performance for',
        'today': 'today',
        'vs yesterday': 'vs yesterday',
        'Total Sales Today': 'Total Sales Today',
        'Today\'s Revenue': 'Today\'s Revenue',
        'Festival Offer Mode': 'Festival Offer Mode',
        'Enabled': 'Enabled',
        'Disabled': 'Disabled',
        'Active Festival Offers': 'Active Festival Offers',
        'Valid until:': 'Valid until:',
        'No active festival offers found.': 'No active festival offers found.',
        'Create one in the Admin Panel.': 'Create one in the Admin Panel.',
        'Revenue Overview': 'Revenue Overview',

        // Ledger / Reports Page
        'Total Sales Revenue': 'Total Sales Revenue',
        'Income Stream': 'Income Stream',
        'Total Procurement': 'Total Procurement',
        'Capital Outflow': 'Capital Outflow',
        'Operational Balance': 'Operational Balance',
        'Net Margins': 'Net Margins',
        'Sales Ledger': 'Sales Ledger',
        'Purchase Ledger': 'Purchase Ledger',
        'GST Report': 'GST Report',
        'Add Purchase': 'Add Purchase',
        'Export PDF': 'Export PDF',
        'Outbound Customer Invoices': 'Outbound Customer Invoices',
        'Invoice ID': 'Invoice ID',
        'Date': 'Date',
        'Payment Mode': 'Payment Mode',
        'Invoice Total': 'Invoice Total',
        'Inbound Vendor Procurement': 'Inbound Vendor Procurement',
        'Reference': 'Reference',
        'Supplier / Vendor': 'Supplier / Vendor',
        'Bill Reference': 'Bill Reference',
        'Procured Items': 'Procured Items',
        'Total Cost': 'Total Cost',
        'Collections Summary': 'Collections Summary',
        'Total Net Sales (Taxable)': 'Total Net Sales (Taxable)',
        'CGST Collected': 'CGST Collected',
        'SGST Collected': 'SGST Collected',
        'Total Tax Payable': 'Total Tax Payable',
        'Live Tax Slab Breakdown': 'Live Tax Slab Breakdown',
        'Tax Slab Rate': 'Tax Slab Rate',
        'Taxable Net Value': 'Taxable Net Value',
        'Combined Tax': 'Combined Tax',
        'Detailed GSTR-1 Invoice Matrix': 'Detailed GSTR-1 Invoice Matrix',
        'Reference ID': 'Reference ID',
        'Billing Date': 'Billing Date',
        'Purchaser / GSTIN': 'Purchaser / GSTIN',
        'Gross Amount': 'Gross Amount',
        'Add Purchase Invoice': 'Add Purchase Invoice',
        'Record stock procurement and automatically increment inventory counts.': 'Record stock procurement and automatically increment inventory counts.',
        'Supplier Vendor': 'Supplier Vendor',
        'Bill Reference #': 'Bill Reference #',
        'Procurement Mode': 'Procurement Mode',
        'Procured Product': 'Procured Product',
        'Unit Cost (₹)': 'Unit Cost (₹)',
        'Quantity': 'Quantity',
        'Gross Outflow Total': 'Gross Outflow Total',
        'Post Procurement Invoice': 'Post Procurement Invoice',

        // Periodical Analytics Page
        'Monthly Sales': 'Monthly Sales',
        'Quarterly Sales': 'Quarterly Sales',
        'Yearly Sales': 'Yearly Sales',
        'Print PDF Report': 'Print PDF Report',
        'Monthly Revenue Velocity': 'Monthly Revenue Velocity',
        'Period-over-period gross billing performance': 'Period-over-period gross billing performance',
        'Historical Monthly Aggregates': 'Historical Monthly Aggregates',
        'Billing Period': 'Billing Period',
        'Invoice Volumes': 'Invoice Volumes',
        'Average Order Size (AOV)': 'Average Order Size (AOV)',
        'Total Value Collected': 'Total Value Collected',
        'Historical Quarterly Aggregates': 'Historical Quarterly Aggregates',
        'Historical Annual Aggregates': 'Historical Annual Aggregates',
        'Billing Year': 'Billing Year',

        // Tax & Profit Reporter Page
        'Gross Revenue': 'Gross Revenue',
        'Turnover Pool': 'Turnover Pool',
        'Operating Cost': 'Operating Cost',
        'GST Collected': 'GST Collected',
        'Outward Liability': 'Outward Liability',
        'Net Profit Margin': 'Net Profit Margin',
        'Net Retained Margin': 'Net Retained Margin',
        'Revenue vs Operating Cost Velocity': 'Revenue vs Operating Cost Velocity',
        'Historical comparative cashflow trend matrix': 'Historical comparative cashflow trend matrix',
        'Sales': 'Sales',
        'Cost': 'Cost',
        'Comprehensive Periodic Profit & Tax Grid': 'Comprehensive Periodic Profit & Tax Grid',
        'Print': 'Print',
        'Fiscal Month': 'Fiscal Month',
        'Gross Sales (Turnover)': 'Gross Sales (Turnover)',
        'Outward Tax (GST)': 'Outward Tax (GST)',
        'Operating Expenses': 'Operating Expenses',
        'Retained Net Profit': 'Retained Net Profit',
        'Profit Margin %': 'Profit Margin %',

        // Festival Offers Page
        'Global Festival Offer Mode': 'Global Festival Offer Mode',
        'When enabled, active offers will be automatically applied at the POS.': 'When enabled, active offers will be automatically applied at the POS.',
        'MODE ACTIVE': 'MODE ACTIVE',
        'MODE INACTIVE': 'MODE INACTIVE',
        'Available Offers': 'Available Offers',
        'Create New Offer': 'Create New Offer',
        'All Products': 'All Products',
        'Active Now': 'Active Now',
        'Scheduled / Expired': 'Scheduled / Expired',

        // Roles and general descriptions
        'Super Admin': 'Super Admin',
        'Admin': 'Admin',
        'Cashier': 'Cashier',
        'Manager': 'Manager',

        // Months (Full and short)
        'January': 'January', 'February': 'February', 'March': 'March', 'April': 'April',
        'May': 'May', 'June': 'June', 'July': 'July', 'August': 'August',
        'September': 'September', 'October': 'October', 'November': 'November', 'December': 'December',
        'Jan': 'Jan', 'Feb': 'Feb', 'Mar': 'Mar', 'Apr': 'Apr', 'Jun': 'Jun', 'Jul': 'Jul', 'Aug': 'Aug', 'Sep': 'Sep', 'Oct': 'Oct', 'Nov': 'Nov', 'Dec': 'Dec',

        // Insights / Intelligence App Additional Words
        'Settings': 'Settings',
        'Smart Insights & Predictions': 'Smart Insights & Predictions',
        'Shop Operations Intelligence': 'Shop Operations Intelligence',
        'Real-time alerts, sales trajectory trends, inventory velocity, and demand forecasts.': 'Real-time alerts, sales trajectory trends, inventory velocity, and demand forecasts.',
        'Manage Batches': 'Manage Batches',
        'Operations Alert Feed': 'Operations Alert Feed',
        'All operations are running smoothly. No active alerts found!': 'All operations are running smoothly. No active alerts found!',
        'Sales Performance Trajectory': 'Sales Performance Trajectory',
        'Total revenue collected this calendar month.': 'Total revenue collected this calendar month.',
        'Last Month': 'Last Month',
        'Stable': 'Stable',
        'Top Selling Items': 'Top Selling Items',
        'No sales recorded in the last 30 days.': 'No sales recorded in the last 30 days.',
        'Slow-Moving Stock': 'Slow-Moving Stock',
        'No slow-moving products. Inventory moving quickly!': 'No slow-moving products. Inventory moving quickly!',
        'Dead Stock Alerts': 'Dead Stock Alerts',
        'No dead stock recorded. Healthy product cycle.': 'No dead stock recorded. Healthy product cycle.',
        'Demand Forecast & Restocking Guide': 'Demand Forecast & Restocking Guide',
        'Product Name': 'Product Name',
        'Avg Daily Sales': 'Avg Daily Sales',
        'Expected next Week': 'Expected next Week',
        'Expected next Month': 'Expected next Month',
        'Current Stock': 'Current Stock',
        'Suggested Restock': 'Suggested Restock',
        'Demand Tag': 'Demand Tag',
        'No physical products found in the catalog to forecast demand.': 'No physical products found in the catalog to forecast demand.',
        'Actual vs. Forecasted Weekly Demand Trend': 'Actual vs. Forecasted Weekly Demand Trend',
        'Actual Weekly Demand': 'Actual Weekly Demand',
        'Forecasted Weekly Demand': 'Forecasted Weekly Demand',
        'Current Week': 'Current Week',
        'Sufficient': 'Sufficient',
        'High Velocity': 'High Velocity',
        'Normal': 'Normal',
        'Stock depletion alert': 'Stock depletion alert',
        'Low stock warning': 'Low stock warning',
        'Expired inventory': 'Expired inventory',
        'Expiry warning': 'Expiry warning',
        'Sales performance warning': 'Sales performance warning',
        'Smart Insights & Forecasting | Retail Billing': 'Smart Insights & Forecasting | Retail Billing',
        'Weekly Demand Trend': 'Weekly Demand Trend',
        'Weekly Demand': 'Weekly Demand',
        'Sold': 'Sold',
        'Sold (30d)': 'Sold (30d)',
        'Stock:': 'Stock:',
        'Value:': 'Value:',
        'Batch & Expiry Management | Retail Billing': 'Batch & Expiry Management | Retail Billing',
        'Batch & Expiry Tracking': 'Batch & Expiry Tracking',
        'Active Batches': 'Active Batches',
        'Expired Batches': 'Expired Batches',
        'Expiring Soon': 'Expiring Soon',
        'Add New Batch': 'Add New Batch',
        'Search batch number or SKU...': 'Search batch number or SKU...',
        'Pricing and checkout automatically select oldest unexpired batches first.': 'Pricing and checkout automatically select oldest unexpired batches first.',
        'Batch Number': 'Batch Number',
        'Mfg Date': 'Mfg Date',
        'Expiry Date': 'Expiry Date',
        'Sold Out': 'Sold Out',
        'Healthy': 'Healthy',
        'Delete Batch': 'Delete Batch',
        'Are you sure you want to remove batch': 'Are you sure you want to remove batch',
        'This will adjust the product\'s overall stock quantity accordingly.': 'This will adjust the product\'s overall stock quantity accordingly.',
        'Register Inventory Batch': 'Register Inventory Batch',
        'Select Product': 'Select Product',
        '-- Select Product --': '-- Select Product --',
        'Mfg Date (Optional)': 'Mfg Date (Optional)',
        'Initial Batch Stock Quantity': 'Initial Batch Stock Quantity',
        'Save Batch': 'Save Batch',
        'No batches currently loaded. Register a batch during purchase entries or click "Add New Batch".': 'No batches currently loaded. Register a batch during purchase entries or click "Add New Batch".',
        'Intelligence Settings | Retail Billing': 'Intelligence Settings | Retail Billing',
        'Intelligence & Dynamic Pricing Settings': 'Intelligence & Dynamic Pricing Settings',
        'Advanced Control Panel': 'Advanced Control Panel',
        'Enable features, modify alert thresholds, and customize dynamic pricing rules.': 'Enable features, modify alert thresholds, and customize dynamic pricing rules.',
        'Email Alert Digest Now': 'Email Alert Digest Now',
        'Save Configurations': 'Save Configurations',
        'Active Modules': 'Active Modules',
        'Calculates average daily sales velocity, predicts product stock-out dates, and warns about dead stock.': 'Calculates average daily sales velocity, predicts product stock-out dates, and warns about dead stock.',
        'Demand Forecasting': 'Demand Forecasting',
        'Predicts sales for next week and next month using historical sales data and weighted trends, then suggests restocking amounts.': 'Predicts sales for next week and next month using historical sales data and weighted trends, then suggests restocking amounts.',
        'Dynamic Pricing System': 'Dynamic Pricing System',
        'Automatically adjusts prices in the POS catalog based on low stock quantities, high sales demand levels, and near-expiry clearance rules.': 'Automatically adjusts prices in the POS catalog based on low stock quantities, high sales demand levels, and near-expiry clearance rules.',
        'Operation Thresholds': 'Operation Thresholds',
        'Alerts dashboard and triggers low stock price markup when stock drops below this value.': 'Alerts dashboard and triggers low stock price markup when stock drops below this value.',
        'Expiry Alert Threshold (Days)': 'Expiry Alert Threshold (Days)',
        'Generates warning alerts and applies clearance discount rules when a batch is within this expiry window.': 'Generates warning alerts and applies clearance discount rules when a batch is within this expiry window.',
        'Dynamic Pricing Rules (%)': 'Dynamic Pricing Rules (%)',
        'Increases pricing by this percentage when product stock is below your low stock threshold.': 'Increases pricing by this percentage when product stock is below your low stock threshold.',
        'Increases base price when average sales exceed 1.5 units per day over the last 7 days.': 'Increases base price when average sales exceed 1.5 units per day over the last 7 days.',
        'Deducts this percentage from standard pricing when the active stock batch is expiring soon.': 'Deducts this percentage from standard pricing when the active stock batch is expiring soon.',
        'Admin (Shop Owner)': 'Admin (Shop Owner)',
        'SHOP OWNER': 'SHOP OWNER',
        'Insights': 'Insights',
        'Batches': 'Batches',
        'units': 'units',
        'Units': 'Units',

        // Plans & Subscriptions / Super Admin
        'Manage Subscription Plans': 'Manage Subscription Plans',
        'Plans & Tiers Command Center': 'Plans & Tiers Command Center',
        'Super Admin Console': 'Super Admin Console',
        'Subscription Plans': 'Subscription Plans',
        'Create, modify, and delete subscription tiers. Dynamic changes will apply immediately to new and renewing businesses.': 'Create, modify, and delete subscription tiers. Dynamic changes will apply immediately to new and renewing businesses.',
        'Add New Plan': 'Add New Plan',
        'Create Plan': 'Create Plan',
        'No Plans Created': 'No Plans Created',
        'Create your first subscription tier with custom feature flags.': 'Create your first subscription tier with custom feature flags.',
        'Edit Details': 'Edit Details',
        'Delete Plan': 'Delete Plan',
        'Are you sure you want to delete this plan? This operation cannot be undone.': 'Are you sure you want to delete this plan? This operation cannot be undone.',
        'No description provided for this plan.': 'No description provided for this plan.',

        // Plan Names, Badges & Categories
        'Starter Outlet': 'Starter Outlet',
        'Growing Retail': 'Growing Retail',
        'Most Popular Choice': 'Most Popular Choice',
        'AI & Multi-Lane Enterprise': 'AI & Multi-Lane Enterprise',
        'Custom Tier': 'Custom Tier',
        'Basic Tier': 'Basic Tier',
        'Standard Tier': 'Standard Tier',
        'Premium Tier': 'Premium Tier',
        'Basic': 'Basic',
        'Standard': 'Standard',
        'Premium': 'Premium',

        // Plan Descriptions
        'Essential point of sale & inventory for single-counter stores.': 'Essential point of sale & inventory for single-counter stores.',
        'Complete inventory automation, FIFO batches, and statutory GST reports.': 'Complete inventory automation, FIFO batches, and statutory GST reports.',
        'Prophet AI demand forecasting, dynamic pricing, and hands-free voice querying.': 'Prophet AI demand forecasting, dynamic pricing, and hands-free voice querying.',
        'Essential features for small shops. Includes core billing, simple inventory, and basic dashboard analytics.': 'Essential features for small shops. Includes core billing, simple inventory, and basic dashboard analytics.',
        'Perfect for growing businesses. Adds supplier management, purchase orders, batch & expiry tracking, festival offers, and advanced reports.': 'Perfect for growing businesses. Adds supplier management, purchase orders, batch & expiry tracking, festival offers, and advanced reports.',
        'The complete intelligent store solution. Unlocks all features including Smart AI Insights, Demand Forecasting, Dynamic Auto-Pricing, and unlimited cashier accounts.': 'The complete intelligent store solution. Unlocks all features including Smart AI Insights, Demand Forecasting, Dynamic Auto-Pricing, and unlimited cashier accounts.',

        // Plan Features & Durations (Exact matches from the user image)
        'Cashier Limit': 'Cashier Limit',
        'Festival Offers': 'Festival Offers',
        'Batch Tracking': 'Batch Tracking',
        'Advanced Reports': 'Advanced Reports',
        'Smart Insights (AI)': 'Smart Insights (AI)',
        'Smart Insights': 'Smart Insights',
        'Demand Forecasting': 'Demand Forecasting',
        'Dynamic Pricing': 'Dynamic Pricing',
        'Unlimited Cashiers & Checkout Lanes': 'Unlimited Cashiers & Checkout Lanes',
        'Unlimited Cashiers': 'Unlimited Cashiers',
        'Unlimited': 'Unlimited',
        '3 Months': '3 Months',
        '6 Months': '6 Months',
        '1 Year': '1 Year',
        '3 mos': '3 mos',
        '6 mos': '6 mos',
        '1 yr': '1 yr',
        'Approx. ₹400 / mo': 'Approx. ₹400 / mo',
        'Approx. ₹900 / mo': 'Approx. ₹900 / mo',
        'Approx. ₹1,800 / mo': 'Approx. ₹1,800 / mo',
        'Approx. ₹366 / mo': 'Approx. ₹366 / mo',
        'Approx. ₹833 / mo': 'Approx. ₹833 / mo',
        'Approx. ₹1,666 / mo': 'Approx. ₹1,666 / mo',
        'Approx. ₹333 / mo': 'Approx. ₹333 / mo',
        'Approx. ₹750 / mo': 'Approx. ₹750 / mo',
        'Approx. ₹1,500 / mo': 'Approx. ₹1,500 / mo',

        // Single component words (to prevent untranslated fragments if mixed)
        'Limit': 'Limit',
        'Festival': 'Festival',
        'Tracking': 'Tracking',
        'Advanced': 'Advanced',
        'Reports': 'Reports',
        'Smart': 'Smart',
        'Pricing': 'Pricing',
        'Dynamic': 'Dynamic',
        'Forecasting': 'Forecasting',
        'Tier': 'Tier',
        'Tiers': 'Tiers',
        'Plan': 'Plan',
        'Plans': 'Plans',
        'Month': 'Month',
        'Months': 'Months',
        'Year': 'Year',
        'Years': 'Years',
        'Super Admin': 'Super Admin',
        'Command Center': 'Command Center',

        // Plan Form Page
        'Define pricing details and configure permitted module locks.': 'Define pricing details and configure permitted module locks.',
        'Plan Name': 'Plan Name',
        'Max Cashier Accounts': 'Max Cashier Accounts',
        'Use -1 for Unlimited': 'Use -1 for Unlimited',
        'Price for 3 Months (INR)': 'Price for 3 Months (INR)',
        'Price for 6 Months (INR)': 'Price for 6 Months (INR)',
        'Price for 1 Year (INR)': 'Price for 1 Year (INR)',
        'Plan Description': 'Plan Description',
        'Features Configuration': 'Features Configuration',
        'Festival Offers module': 'Festival Offers module',
        'Enable promotional/seasonal discounts.': 'Enable promotional/seasonal discounts.',
        'Track inventories by batch numbers & expiry warnings.': 'Track inventories by batch numbers & expiry warnings.',
        'Save Plan Configuration': 'Save Plan Configuration',
        'Save Subscription Plan': 'Save Subscription Plan',
        'Dynamic pricing': 'Dynamic pricing',
        'Unlocks financial vectors, taxes & profit summary.': 'Unlocks financial vectors, taxes & profit summary.',
        'Unlock intelligent AI recommendation panel.': 'Unlock intelligent AI recommendation panel.',
        'AI predictions for products & inventories.': 'AI predictions for products & inventories.',
        'Automate retail pricing thresholds.': 'Automate retail pricing thresholds.',
        'Back to Plans': 'Back to Plans',

        // Super Admin Dashboard / Command Center Elements
        'Super Admin Control': 'Super Admin Control',
        'SUPER ADMIN CONTROL': 'SUPER ADMIN CONTROL',
        'System Overview': 'System Overview',
        'Manage active businesses, grant/revoke licenses, configure modules, and view system-wide performance metrics.': 'Manage active businesses, grant/revoke licenses, configure modules, and view system-wide performance metrics.',
        'Add New Business': 'Add New Business',
        '+ Add New Business': '+ Add New Business',
        'Total Businesses': 'Total Businesses',
        'Active Licenses': 'Active Licenses',
        'System Total Billing': 'System Total Billing',
        'Subscription Revenue': 'Subscription Revenue',
        'Business Register': 'Business Register',
        'Shop/Business Name': 'Shop/Business Name',
        'SHOP/BUSINESS NAME': 'SHOP/BUSINESS NAME',
        'Owner & Contacts': 'Owner & Contacts',
        'OWNER & CONTACTS': 'OWNER & CONTACTS',
        'Active Plan / Expiry': 'Active Plan / Expiry',
        'Active Plan': 'Active Plan',
        'Volume / Rev': 'Volume / Rev',
        'VOLUME / REV': 'VOLUME / REV',
        'Volume': 'Volume',
        'Rev': 'Rev',
        'GSTIN:': 'GSTIN:',
        'Expires:': 'Expires:',
        'Invoices': 'Invoices',
        '0 Invoices': '0 Invoices',
        'Block': 'Block',
        'Unblock': 'Unblock',
        'Lifetime / None': 'Lifetime / None',
        'Lifetime': 'Lifetime',
        'None': 'None',
        'Unknown': 'Unknown',
        'No Plan': 'No Plan',
        'New Payment Received!': 'New Payment Received!',
        'ago': 'ago',
        'Subscription Payments History': 'Subscription Payments History',
        'Payment / UPI Details': 'Payment / UPI Details',
        'No UTR submitted': 'No UTR submitted',
        'Success': 'Success',
        'Failed': 'Failed',
        'Pending': 'Pending',
        'Approve': 'Approve',
        'Reject': 'Reject',
        'No businesses registered in the network.': 'No businesses registered in the network.',
        'No subscription payment records found.': 'No subscription payment records found.',
        'Add Business & Admin Account': 'Add Business & Admin Account',
        'Edit Business Details': 'Edit Business Details',
        'Business Name': 'Business Name',
        'Owner Name': 'Owner Name',
        'Business Address': 'Business Address',
        'Business Logo': 'Business Logo',
        'Admin Credentials': 'Admin Credentials',
        'Register Business': 'Register Business',
        'Save Changes': 'Save Changes',
        'Corporate Email': 'Corporate Email',
        'Business Email Address': 'Business Email Address',
        'No logo configured': 'No logo configured',

        // Single Word Fallbacks
        'Total': 'Total',
        'Businesses': 'Businesses',
        'Business': 'Business',
        'System': 'System',
        'Billing': 'Billing',
        'Revenue': 'Revenue',
        'Register': 'Register',
        'Shop': 'Shop',
        'Owner': 'Owner',
        'Contacts': 'Contacts',
        'Expiry': 'Expiry',
        'EXPIRY': 'EXPIRY',
        'Expires': 'Expires',
        'Invoice': 'Invoice',
        'Control': 'Control',
        'CONTROL': 'CONTROL',
        'Licenses': 'Licenses',
        'License': 'License',
        'Blocked': 'Blocked',
        'ACTIVE PLAN / EXPIRY': 'ACTIVE PLAN / EXPIRY',
        'ACTIVE PLAN': 'ACTIVE PLAN',
        'STATUS': 'STATUS',
        'ACTIONS': 'ACTIONS',
        'Demand Forecast': 'Demand Forecast',
        'Cashiers': 'Cashiers',
        'Demo Requests': 'Demo Requests',
        'Pending Demo Requests': 'Pending Demo Requests',
        'Processed Requests Log': 'Processed Requests Log',
        'Review, approve, or decline incoming trial requests. Approving a request creates the business and tenant user with a 3-day Premium subscription.': 'Review, approve, or decline incoming trial requests. Approving a request creates the business and tenant user with a 3-day Premium subscription.',
        'Approve (3 Days)': 'Approve (3 Days)',
        'Approved': 'Approved',
        'Decline': 'Decline',
        'Declined': 'Declined',
        'Date Requested': 'Date Requested',
        'Date Processed': 'Date Processed',
        'Proposed Business': 'Proposed Business',
        'Business / Owner': 'Business / Owner',
        'Desired Credentials': 'Desired Credentials',
        'Access Provisioning': 'Access Provisioning',
        'No pending demo requests at this moment.': 'No pending demo requests at this moment.',
        'No historical requests found.': 'No historical requests found.',
        'Current Plan:': 'Current Plan:',
        'Current Plan': 'Current Plan',
        'Select Your New Plan': 'Select Your New Plan',
        'Renew Current Plan': 'Renew Current Plan',
        'Choose & Pay': 'Choose & Pay',
        '1 Year (12m)': '1 Year (12m)',
        'Duration: 3 Months': 'Duration: 3 Months',
        'Duration:': 'Duration:',
        'Duration': 'Duration',
        'Amount': 'Amount',
        'Expires on:': 'Expires on:',
        'Paid amount:': 'Paid amount:',
        'Approx.': 'Approx.',
        '/ mo': '/ mo',
        'Buyer GSTIN': 'Buyer GSTIN',

        // Forgot Password & Security Settings
        'Forgot Password?': 'Forgot Password?',
        'Forgot Password': 'Forgot Password',
        'Reset Password': 'Reset Password',
        'Password Recovery': 'Password Recovery',
        'Six-Digit Verification Code': 'Six-Digit Verification Code',
        '6-Digit Verification Code': '6-Digit Verification Code',
        'Security Question & Answer': 'Security Question & Answer',
        'Security Question': 'Security Question',
        'Security Answer': 'Security Answer',
        'Choose Recovery Method': 'Choose Recovery Method',
        'Method 1: 6-Digit OTP Code': 'Method 1: 6-Digit OTP Code',
        'Method 2: Preconfigured Security Question': 'Method 2: Preconfigured Security Question',
        'Send 6-Digit Code': 'Send 6-Digit Code',
        'Verify Code & Reset Password': 'Verify Code & Reset Password',
        'Verify Answer & Reset Password': 'Verify Answer & Reset Password',
        'Enter 6-Digit Code': 'Enter 6-Digit Code',
        'Enter Your Security Answer': 'Enter Your Security Answer',
        'New Password': 'New Password',
        'Confirm New Password': 'Confirm New Password',
        'Update Password': 'Update Password',
        'Password reset successful! You can now log in.': 'Password reset successful! You can now log in.',
        'Security Settings': 'Security Settings',
        'Preconfigure Security Question': 'Preconfigure Security Question',
        'Configure your personal security question to recover your account if you forget your password.': 'Configure your personal security question to recover your account if you forget your password.',
        'Select a question...': 'Select a question...',
        'What was the name of your first school?': 'What was the name of your first school?',
        'What city was your business or birth place?': 'What city was your business or birth place?',
        'What is your mother\'s maiden name?': 'What is your mother\'s maiden name?',
        'What was your childhood nickname?': 'What was your childhood nickname?',
        'What was the name of your first pet?': 'What was the name of your first pet?',
        'Custom Question': 'Custom Question',
        'Your Secret Answer': 'Your Secret Answer',
        'Save Security Settings': 'Save Security Settings',
        'Security question configured successfully.': 'Security question configured successfully.',

        // Complete UI Coverage (Login, Forgot Password, Base, Modals, Billing, Reports, Inventory, Intelligence)
        'Login | Zenelait Infotech Billing': 'Login | Zenelait Infotech Billing',
        'Password Recovery | Zenelait Infotech Billing': 'Password Recovery | Zenelait Infotech Billing',
        'Unlock Secure': 'Unlock Secure',
        'Access Denied: Verified credentials mismatch.': 'Access Denied: Verified credentials mismatch.',
        'Access Denied': 'Access Denied',
        'Access': 'Access',
        'Demo Reqs': 'Demo Reqs',
        'Alerts & Notifications': 'Alerts & Notifications',
        'Clear All': 'Clear All',
        'View Smart Insights Dashboard': 'View Smart Insights Dashboard',
        'RetailPos AI Assistant': 'RetailPos AI Assistant',
        'Active Thread:': 'Active Thread:',
        '-- New Chat --': '-- New Chat --',
        'I am your real-time': 'I am your real-time',
        'I can fetch live report statistics, query catalog stock, or check invoice status. Try clicking one of the quick options below!': 'I can fetch live report statistics, query catalog stock, or check invoice status. Try clicking one of the quick options below!',
        'Ask about sales, stock, invoices...': 'Ask about sales, stock, invoices...',
        'AI is thinking...': 'AI is thinking...',
        'Pending Demos': 'Pending Demos',
        'Pending Payments': 'Pending Payments',
        'System Help': 'System Help',
        "Today's Sales": "Today's Sales",
        'Price Check': 'Price Check',
        'Top Sellers': 'Top Sellers',
        'Last Month Report': 'Last Month Report',
        'Restocking Guide': 'Restocking Guide',
        'Help': 'Help',
        'Hello': 'Hello',
        'Preconfigure recovery options for your account.': 'Preconfigure recovery options for your account.',
        'Logged in as': 'Logged in as',
        'Recovery Email (for 6-digit code)': 'Recovery Email (for 6-digit code)',
        'Recovery Email': 'Recovery Email',
        'A 6-digit verification code will be sent to this email if you select Code recovery.': 'A 6-digit verification code will be sent to this email if you select Code recovery.',
        'Preconfigured Security Question': 'Preconfigured Security Question',
        'Preconfigured Question': 'Preconfigured Question',
        'This answer will be required if you choose Question recovery.': 'This answer will be required if you choose Question recovery.',
        'Security Question & Answer are actively configured!': 'Security Question & Answer are actively configured!',
        'Security Question is not configured yet. Set one up to enable instant self-service recovery!': 'Security Question is not configured yet. Set one up to enable instant self-service recovery!',
        'Enter or confirm your security question': 'Enter or confirm your security question',
        'Enter your secret answer': 'Enter your secret answer',
        'e.g. employee@company.com': 'e.g. employee@company.com',
        'e.g., employee@company.com': 'e.g., employee@company.com',
        'e.g., store_cashier_1': 'e.g., store_cashier_1',
        'e.g. 123 Main St, Suite 400': 'e.g. 123 Main St, Suite 400',
        'e.g. BATCH-2026-A': 'e.g. BATCH-2026-A',
        'e.g. Diwali Mega Sale': 'e.g. Diwali Mega Sale',
        'e.g. Wireless Mouse or Consultation Fees': 'e.g. Wireless Mouse or Consultation Fees',
        'customer@example.com': 'customer@example.com',
        'buyer@example.com': 'buyer@example.com',
        'Full Name': 'Full Name',
        'Mobile': 'Mobile',
        '15-digit GSTIN': '15-digit GSTIN',
        'Name': 'Name',
        'Phone': 'Phone',
        'No customers found. Customers can be added manually or automatically during billing.': 'No customers found. Customers can be added manually or automatically during billing.',
        'Your Tax Invoice Summary': 'Your Tax Invoice Summary',
        'Dear': 'Dear',
        'Thank you for shopping at': 'Thank you for shopping at',
        'Your transaction has been processed successfully. Please find a summary of your tax invoice details below.': 'Your transaction has been processed successfully. Please find a summary of your tax invoice details below.',
        'Items Purchased': 'Items Purchased',
        'Item Description': 'Item Description',
        'Item / Description': 'Item / Description',
        'Item Name': 'Item Name',
        'Qty': 'Qty',
        'Subtotal (Excl. Tax):': 'Subtotal (Excl. Tax):',
        'Subtotal (Tax Excl.):': 'Subtotal (Tax Excl.):',
        'CGST (Central):': 'CGST (Central):',
        'SGST (State):': 'SGST (State):',
        'CGST (Central)': 'CGST (Central)',
        'SGST (State)': 'SGST (State)',
        'Discount': 'Discount',
        'Grand Total:': 'Grand Total:',
        'To view details, print, or download a PDF original invoice:': 'To view details, print, or download a PDF original invoice:',
        'View Online Invoice': 'View Online Invoice',
        'This is an automatically generated email billing notification. Please do not reply.': 'This is an automatically generated email billing notification. Please do not reply.',
        'All Products': 'All Products',
        'Selected Scope': 'Selected Scope',
        'Priority (Higher = Priority)': 'Priority (Higher = Priority)',
        'Priority:': 'Priority:',
        'No offers created yet': 'No offers created yet',
        'Start by creating your first festival discount offer.': 'Start by creating your first festival discount offer.',
        '+ Create Offer Now': '+ Create Offer Now',
        'Value (e.g. 20)': 'Value (e.g. 20)',
        'Offer Details': 'Offer Details',
        'Configure your seasonal discount parameters below.': 'Configure your seasonal discount parameters below.',
        'Offer Name': 'Offer Name',
        'Discount Type': 'Discount Type',
        'Percentage (%)': 'Percentage (%)',
        'Fixed Amount (₹)': 'Fixed Amount (₹)',
        'Discount Value': 'Discount Value',
        'Start Date': 'Start Date',
        'End Date': 'End Date',
        'Target Audience': 'Target Audience',
        'Choose which products this offer applies to.': 'Choose which products this offer applies to.',
        'Apply to All Products': 'Apply to All Products',
        'Select Categories': 'Select Categories',
        'Select Products': 'Select Products',
        'Save Offer': 'Save Offer',
        'Back to POS': 'Back to POS',
        'Share on WhatsApp': 'Share on WhatsApp',
        'Download Image': 'Download Image',
        'Invoice Number': 'Invoice Number',
        'Date & Time': 'Date & Time',
        'Applied': 'Applied',
        'Billed To (Buyer)': 'Billed To (Buyer)',
        'Payment Status:': 'Payment Status:',
        'Payment Method:': 'Payment Method:',
        'Unit Price': 'Unit Price',
        'GST Rate': 'GST Rate',
        'Tax Breakdown (GST)': 'Tax Breakdown (GST)',
        'Total Tax (CGST + SGST):': 'Total Tax (CGST + SGST):',
        'Computer Generated Invoice - No Physical Signature Required': 'Computer Generated Invoice - No Physical Signature Required',
        'Thank you for your business!': 'Thank you for your business!',
        'A copy of': 'A copy of',
        'will be dispatched instantly.': 'will be dispatched instantly.',
        'Recipient Email': 'Recipient Email',
        'Send Invoice': 'Send Invoice',
        'Ready to Share?': 'Ready to Share?',
        'Click "Share Now" to send your invoice directly as an image on WhatsApp.': 'Click "Share Now" to send your invoice directly as an image on WhatsApp.',
        'Share Now': 'Share Now',
        'Cart': 'Cart',
        'No products found. Add products in inventory.': 'No products found. Add products in inventory.',
        'Back to Staff List': 'Back to Staff List',
        'Create Cashier Account': 'Create Cashier Account',
        'Edit Cashier Account': 'Edit Cashier Account',
        'For:': 'For:',
        'Access Username': 'Access Username',
        'Username must be unique across the system.': 'Username must be unique across the system.',
        'Secure Temporary Password': 'Secure Temporary Password',
        'Give your staff a secure password to access their terminal dashboard.': 'Give your staff a secure password to access their terminal dashboard.',
        'Create Staff Account': 'Create Staff Account',
        'Subscription Expiring Soon!': 'Subscription Expiring Soon!',
        'Your active plan': 'Your active plan',
        'will expire in': 'will expire in',
        'Please renew your subscription to avoid service interruption.': 'Please renew your subscription to avoid service interruption.',
        'Renew Now': 'Renew Now',
        'Global toggle status': 'Global toggle status',
        'OFF': 'OFF',
        'Account:': 'Account:',
        'Update Password (Optional)': 'Update Password (Optional)',
        'Leave blank to keep the current password.': 'Leave blank to keep the current password.',
        'Create cashier logins to access the POS terminal. Cashier accounts are restricted to sales and billing only.': 'Create cashier logins to access the POS terminal. Cashier accounts are restricted to sales and billing only.',
        'Add Cashier': 'Add Cashier',
        'Role': 'Role',
        'Joined': 'Joined',
        'No Cashiers Yet': 'No Cashiers Yet',
        'Create your first Cashier account so your employees can log in and handle billing.': 'Create your first Cashier account so your employees can log in and handle billing.',
        'Create First Account': 'Create First Account',
        'Provide details about features included in this tier...': 'Provide details about features included in this tier...',
        'Search by ID, customer, vendor, bill #...': 'Search by ID, customer, vendor, bill #...',
        'From:': 'From:',
        'To:': 'To:',
        'All Payment Modes': 'All Payment Modes',
        'Store Credit (Ledger)': 'Store Credit (Ledger)',
        'Store Credit': 'Store Credit',
        'Reset': 'Reset',
        'No invoices match your filters.': 'No invoices match your filters.',
        'No outbound invoices detected.': 'No outbound invoices detected.',
        'No procurement records match your filters.': 'No procurement records match your filters.',
        'No procurement records found. Create one to increment stock.': 'No procurement records found. Create one to increment stock.',
        'No transactional GST entries logged yet.': 'No transactional GST entries logged yet.',
        '-- Unregistered --': '-- Unregistered --',
        'No GST records match your filters.': 'No GST records match your filters.',
        'No recent outbound invoices discovered.': 'No recent outbound invoices discovered.',
        '-- Select Supplier --': '-- Select Supplier --',
        'Cash Payment': 'Cash Payment',
        'UPI / Digital Transfer': 'UPI / Digital Transfer',
        '-- Select Stocked Item --': '-- Select Stocked Item --',
        'Complete Subscription Order': 'Complete Subscription Order',
        'Secure UPI Payment with Dynamic QR Code': 'Secure UPI Payment with Dynamic QR Code',
        'Plan Selected': 'Plan Selected',
        'Total Payable': 'Total Payable',
        'Rs.': 'Rs.',
        'Scan QR to Pay via any UPI App': 'Scan QR to Pay via any UPI App',
        'Receiver UPI ID': 'Receiver UPI ID',
        'Enter 12-Digit UPI Transaction ID / UTR': 'Enter 12-Digit UPI Transaction ID / UTR',
        'Make the payment in your UPI app, then copy and paste the 12-digit transaction/UTR reference ID here.': 'Make the payment in your UPI app, then copy and paste the 12-digit transaction/UTR reference ID here.',
        'Submit Payment for Verification': 'Submit Payment for Verification',
        'Go Back & Cancel': 'Go Back & Cancel',
        'Subscription Expired': 'Subscription Expired',
        'The subscription for': 'The subscription for',
        'has expired or has been deactivated by the system administrator.': 'has expired or has been deactivated by the system administrator.',
        'As the administrator/owner of this shop, you can renew your subscription immediately using Razorpay, or change your active plan tier.': 'As the administrator/owner of this shop, you can renew your subscription immediately using Razorpay, or change your active plan tier.',
        'Renew or Upgrade Subscription': 'Renew or Upgrade Subscription',
        'Staff Notification': 'Staff Notification',
        'Please contact your shop manager or business administrator to renew the subscription so you can resume sales.': 'Please contact your shop manager or business administrator to renew the subscription so you can resume sales.',
        'Log Out': 'Log Out',
        'Your Subscription Status': 'Your Subscription Status',
        'Shop Name:': 'Shop Name:',
        'Expired / Suspended': 'Expired / Suspended',
        'Upgrade or renew your plan using Razorpay. Select your preferred billing cycle below:': 'Upgrade or renew your plan using Razorpay. Select your preferred billing cycle below:',
        'No billing data recorded.': 'No billing data recorded.',
        'Fiscal Year': 'Fiscal Year',
        'successfully purchased plan': 'successfully purchased plan',
        'Ref:': 'Ref:',
        'Username:': 'Username:',
        'Email / Username': 'Email / Username',
        'Username': 'Username',
        'Password': 'Password',
        'Phone:': 'Phone:',
        'No multi-stream financial data discovery logged yet.': 'No multi-stream financial data discovery logged yet.',
        'Expired': 'Expired',
        'Intelligence Modules Disabled': 'Intelligence Modules Disabled',
        'Smart Insights and Forecasting are currently turned off. Go to Settings to enable them.': 'Smart Insights and Forecasting are currently turned off. Go to Settings to enable them.',
        'Standard / Premium Only': 'Standard / Premium Only',
        'Premium Only': 'Premium Only',
        'Enables tracking of product batches, expiry dates, and intelligent older-batch-first checkout handling.': 'Enables tracking of product batches, expiry dates, and intelligent older-batch-first checkout handling.',
        'Premium Feature Locked': 'Premium Feature Locked',
        'Low Stock Markup': 'Low Stock Markup',
        'High Demand Markup': 'High Demand Markup',
        'Clearance Discount': 'Clearance Discount',
        'Item Name': 'Item Name',
        'Add Product / Service': 'Add Product / Service',
        'HSN/SAC Code': 'HSN/SAC Code',
        'Product Image (Optional Override)': 'Product Image (Optional Override)',
        'Reset your password securely via 6-digit code or preconfigured security question.': 'Reset your password securely via 6-digit code or preconfigured security question.',
        'Operator / Account Username': 'Operator / Account Username',
        'Enter your username': 'Enter your username',
        'Min 6 characters': 'Min 6 characters',
        'Re-enter password': 'Re-enter password',
        'Enter your preconfigured answer': 'Enter your preconfigured answer',
        'Find Account': 'Find Account',
        'Account Verified': 'Account Verified',
        'Option 1': 'Option 1',
        'Option 2': 'Option 2',
        'Six-Digit Code': 'Six-Digit Code',
        'Verification Code Issued:': 'Verification Code Issued:',
        'Choose different account': 'Choose different account',
        'Password Reset Successful!': 'Password Reset Successful!',
        'Your account password has been dynamically updated. You can now log into your console terminal with your new password.': 'Your account password has been dynamically updated. You can now log into your console terminal with your new password.',
        'Proceed to Sign In': 'Proceed to Sign In',
        'Return to Sign In': 'Return to Sign In',
        'Landing Page': 'Landing Page',
        'Recovery Setup': 'Recovery Setup',
        'Preconfigured 6-Digit Recovery Code': 'Preconfigured 6-Digit Recovery Code',
        'Enter 6-digit PIN (e.g. 482915)': 'Enter 6-digit PIN (e.g. 482915)',
        'Enter any 6 digits you remember. Used if you choose 6-Digit Code password recovery.': 'Enter any 6 digits you remember. Used if you choose 6-Digit Code password recovery.',
        'Both 6-Digit Code and Security Question are actively configured!': 'Both 6-Digit Code and Security Question are actively configured!',
        'Configure both your 6-digit code and security question to enable instant self-service password recovery!': 'Configure both your 6-digit code and security question to enable instant self-service password recovery!',
        'Enter Preconfigured 6-Digit Code': 'Enter Preconfigured 6-Digit Code',
        'Enter your 6-digit PIN': 'Enter your 6-digit PIN',
        'This account has not preconfigured a 6-digit recovery code yet. Set it up from your dashboard sidebar': 'This account has not preconfigured a 6-digit recovery code yet. Set it up from your dashboard sidebar',
        'menu, or try Option 2.': 'menu, or try Option 2.',
        'This account has not preconfigured a 6-digit recovery code yet. Set it up from your dashboard sidebar Recovery Setup menu, or try Option 2.': 'This account has not preconfigured a 6-digit recovery code yet. Set it up from your dashboard sidebar Recovery Setup menu, or try Option 2.',
        'days': 'days',
        'day': 'day',
        'months': 'months',
        'for': 'for',
        'in': 'in',
        'of': 'of',
        'and': 'and',
        'Upload Paid Screenshot': 'Upload Paid Screenshot',
        'Screenshot attached': 'Screenshot attached',
        'View Screenshot': 'View Screenshot',
        'Payment Screenshot': 'Payment Screenshot'
    },
    'TA': {
        // Base / Sidebar / Navbar
        'Zenelait Infotech Billing System': 'ஜெனிலைட் இன்ஃபோடெக் பில்லிங் முறைமை',
        'Zenelait Infotech': 'ஜெனிலைட் இன்ஃபோடெக்',
        'Overview': 'மேலோட்டம்',
        'Console': 'கண்ட்ரோல் பேனல்',
        'Dashboard': 'முகப்பு பலகை',
        'Billing (POS)': 'பில்லிங் (POS)',
        'Catalog': 'இருப்புப் பட்டியல்',
        'Offers': 'சலுகைகள்',
        'Customers': 'வாடிக்கையாளர்கள்',
        'Staff': 'பணியாளர்கள்',
        'Ledger': 'கணக்குப்பேடு',
        'Analytics': 'பகுப்பாய்வு',
        'P&L / Tax': 'இலாப நட்ட / வரி',
        'EN': 'TA',
        'Logout': 'வெளியேறு',
        'Good day,': 'இனிய நாள்,',
        'Admin User': 'நிர்வாக பயனர்',
        'Staff Management': 'பணியாளர் மேலாண்மை',
        'New Staff Onboarding': 'புதிய பணியாளர் சேர்க்கை',
        'Super Admin Command Center': 'தலைமை நிர்வாக கட்டளை மையம்',
        'Products & Services': 'தயாரிப்புகள் மற்றும் சேவைகள்',
        'Tax & Profit Reporter': 'வரி மற்றும் லாப அறிக்கை',
        'Periodical Analytics': 'காலமுறை பகுப்பாய்வு',
        'Purchase & Sales Tracking': 'கொள்முதல் மற்றும் விற்பனை கண்காணிப்பு',
        'Point of Sale (POS)': 'விற்பனை புள்ளி (POS)',
        'Tax Invoice': 'வரி விலைப்பட்டியல்',
        'Festival Offer Management': 'திருவிழா சலுகை மேலாண்மை',
        'Customer Management': 'வாடிக்கையாளர் மேலாண்மை',

        // Login Page
        'Return Home': 'முகப்புக்குத் திரும்பு',
        'Unlock Secure ': 'பாதுகாப்பான ',
        'Console Access.': 'கன்சோல் அணுகல்.',
        'Unlock Secure Console Access.': 'பாதுகாப்பான கன்சோல் அணுகலைத் திறக்கவும்.',
        'Seamlessly manage point-of-sale invoicing, complete statutory ledger audit files, and monitor multi-agent performance metrics.': 'பாயிண்ட்-ஆஃப்-சேல் இன்வாய்சிங், சட்டப்பூர்வ கணக்குத் தணிக்கை கோப்புகள் மற்றும் பல முகவர் செயல்திறன் அளவீடுகளை தடையின்றி நிர்வகிக்கவும்.',
        'Operator Sign-In': 'ஆபரேட்டர் உள்நுறைவு',
        'Console Authentication Core v3.0': 'கன்சோல் அங்கீகார கோர் v3.0',
        'Access Identity': 'அணுகல் அடையாளம்',
        'Operator Username': 'ஆபரேட்டர் பயனர் பெயர்',
        'Security Key': 'பாதுகாப்பு சாவி',
        'Reset Path': 'மீட்டமைத்தல் பாதை',
        'SSL Encrypted Client-Session Node': 'SSL குறியாக்கப்பட்ட கிளையன்ட்-அமர்வு முனை',
        'Initialize Connection': 'இணைப்பைத் தொடங்கு',

        // POS
        'Search catalog by name...': 'பெயர் மூலம் இருப்புப் பட்டியலைத் தேடு...',
        'Scan/Type Barcode/SKU...': 'பார்கோடு அல்லது SKU-ஐ ஸ்கேன் செய்யவும்/உள்ளிடவும்...',
        'Open Camera Scan': 'கேமரா ஸ்கேனைத் திற',
        'Scan Product Barcode / QR': 'பொருள் பார்கோடு / QR-ஐ ஸ்கேன் செய்யவும்',
        'Add to Cart': 'கூடையில் சேர்',
        'Cart is empty': 'கூடை காலியாக உள்ளது',
        'Current Invoice': 'தற்போதைய விலைப்பட்டியல்',
        'Clear': 'நீக்கு',
        'Customer Name': 'வாடிக்கையாளர் பெயர்',
        'Phone Number': 'தொலைபேசி எண்',
        'Email': 'மின்னஞ்சல்',
        'GSTIN (B2B Only)': 'GSTIN எண் (B2B மட்டும்)',
        'Subtotal:': 'துணைத்தொகை:',
        'CGST (Central @ 50%):': 'CGST (மத்திய @ 50%):',
        'SGST (State @ 50%):': 'SGST (மாநில @ 50%):',
        'Total GST Tax:': 'மொத்த GST வரி:',
        'Festival Discount:': 'திருவிழா தள்ளுபடி:',
        'Total Amount:': 'மொத்த தொகை:',
        'Send Invoice via WhatsApp': 'WhatsApp மூலம் விலைப்பட்டியலை அனுப்புக',
        'Cash': 'ரொக்கம்',
        'UPI/Card': 'UPI / அட்டை',

        // Customer Page & Forms
        'All Customers': 'அனைத்து வாடிக்கையாளர்கள்',
        'Add Customer': 'வாடிக்கையாளரைச் சேர்',
        'Customer Name *': 'வாடிக்கையாளர் பெயர் *',
        'Phone Number': 'தொலைபேசி எண்',
        'GSTIN (Tax ID)': 'GSTIN (வரி ஐடி)',
        'Email Address': 'மின்னஞ்சல் முகவரி',
        'Save Customer': 'வாடிக்கையாளரைச் சேமி',
        'Delete Customer': 'வாடிக்கையாளரை நீக்கு',
        'Are you sure you want to delete': 'நீங்கள் நிச்சயமாக நீக்க விரும்புகிறீர்களா',
        'This operation is permanent.': 'இந்த நடவடிக்கை நிரந்தரமானது.',
        'Cancel': 'ரத்துசெய்',
        'Delete': 'நீக்கு',
        'Edit': 'திருத்து',

        // Inventory / Catalog Page
        'Search items...': 'பொருட்களைத் தேடு...',
        'Export': 'ஏற்றுமதி',
        'Add Item': 'பொருளைச் சேர்',
        'Item Type': 'பொருளின் வகை',
        'Name / Description': 'பெயர் / விளக்கம்',
        'Price (₹)': 'விலை (₹)',
        'HSN/SAC Code': 'HSN/SAC குறியீடு',
        'GST Rate (%)': 'GST வரி விகிதம் (%)',
        'Initial Stock': 'ஆரம்ப இருப்பு',
        'Product Image (Optional)': 'தயாரிப்பு படம் (விருப்பத்தேர்வு)',
        'Save Item': 'பொருளைச் சேமி',
        'Edit Product / Service': 'தயாரிப்பு / சேவையைத் திருத்து',
        'Update Item Details': 'பொருள் விவரங்களைப் புதுப்பி',
        'Delete Confirmation': 'நீக்குதல் உறுதிப்படுத்தல்',
        'Are you absolutely sure you want to delete': 'நீங்கள் நிச்சயமாக நீக்க விரும்புகிறீர்களா',
        'This operation cannot be undone.': 'இந்தச் செயல்பாட்டை மாற்ற முடியாது.',
        'Confirm Delete': 'நீக்குதலை உறுதிப்படுத்து',
        'Physical Product': 'உடல் தயாரிப்பு',
        'Service / Labor': 'சேவை / உழைப்பு',
        'Service': 'சேவை',
        'Product': 'தயாரிப்பு',
        'In Stock': 'இருப்பில் உள்ளது',
        'Low Stock': 'குறைந்த இருப்பு',
        'Out of Stock': 'இருப்பில்லை',
        'Active': 'செயலில் உள்ளது',
        'Inactive': 'செயலிழந்தது',
        'Type': 'வகை',
        'HSN/SAC': 'HSN/SAC',
        'Price': 'விலை',
        'Stock': 'இருப்பு',
        'Status': 'நிலை',
        'Actions': 'செயல்கள்',

        // Dashboard
        'Live System Operational': 'நேரடி கணினி செயல்பாட்டில் உள்ளது',
        'Here is a quick breakdown of your business performance for': 'இன்றைய உங்கள் வணிகச் செயல்பாட்டின் விரைவான விவரம் இதோ:',
        'today': 'இன்று',
        'vs yesterday': 'நேற்றைய ஒப்பிடுகையில்',
        'Total Sales Today': 'இன்றைய மொத்த விற்பனை',
        'Today\'s Revenue': 'இன்றைய வருவாய்',
        'Festival Offer Mode': 'திருவிழா சலுகை முறைமை',
        'Enabled': 'செயல்படுத்தப்பட்டது',
        'Disabled': 'செயலிழக்கச் செய்யப்பட்டது',
        'Active Festival Offers': 'செயலில் உள்ள திருவிழா சலுகைகள்',
        'Valid until:': 'வரை செல்லுபடியாகும்:',
        'No active festival offers found.': 'செயலில் உள்ள திருவிழா சலுகைகள் எதுவும் இல்லை.',
        'Create one in the Admin Panel.': 'நிர்வாகக் குழுவில் ஒன்றை உருவாக்கவும்.',
        'Revenue Overview': 'வருவாய் மேலோட்டம்',

        // Ledger / Reports Page
        'Total Sales Revenue': 'மொத்த விற்பனை வருவாய்',
        'Income Stream': 'வருவாய் ஓட்டம்',
        'Total Procurement': 'மொத்த கொள்முதல்',
        'Capital Outflow': 'மூலதன வெளியீடு',
        'Operational Balance': 'செயல்பாட்டு இருப்பு',
        'Net Margins': 'நிகர லாபம்',
        'Sales Ledger': 'விற்பனை பதிவேடு',
        'Purchase Ledger': 'கொள்முதல் பதிவேடு',
        'GST Report': 'GST அறிக்கை',
        'Add Purchase': 'கொள்முதலைச் சேர்',
        'Export PDF': 'PDF ஏற்றுமதி',
        'Outbound Customer Invoices': 'வெளிச்செல்லும் வாடிக்கையாளர் விலைப்பட்டியல்கள்',
        'Invoice ID': 'விலைப்பட்டியல் எண்',
        'Date': 'தேதி',
        'Payment Mode': 'பணம் செலுத்தும் முறை',
        'Invoice Total': 'விலைப்பட்டியல் மொத்தம்',
        'Inbound Vendor Procurement': 'உள்வரும் விற்பனையாளர் கொள்முதல்',
        'Reference': 'குறிப்பு எண்',
        'Supplier / Vendor': 'வழங்குநர் / விற்பனையாளர்',
        'Bill Reference': 'பில் குறிப்பு',
        'Procured Items': 'கொள்முதல் செய்யப்பட்ட பொருட்கள்',
        'Total Cost': 'மொத்த செலவு',
        'Collections Summary': 'வசூல் சுருக்கம்',
        'Total Net Sales (Taxable)': 'மொத்த நிகர விற்பனை (வரிக்குரியது)',
        'CGST Collected': 'CGST வசூலிக்கப்பட்டது',
        'SGST Collected': 'SGST வசூலிக்கப்பட்டது',
        'Total Tax Payable': 'மொத்த செலுத்த வேண்டிய வரி',
        'Live Tax Slab Breakdown': 'நேரடி வரி அடுக்கு விவரம்',
        'Tax Slab Rate': 'வரி அடுக்கு விகிதம்',
        'Taxable Net Value': 'வரிக்குரிய நிகர மதிப்பு',
        'Combined Tax': 'ஒருங்கிணைந்த வரி',
        'Detailed GSTR-1 Invoice Matrix': 'விரிவான GSTR-1 விலைப்பட்டியல் மேட்ரிக்ஸ்',
        'Reference ID': 'குறிப்பு ஐடி',
        'Billing Date': 'பில்லிங் தேதி',
        'Purchaser / GSTIN': 'வாங்குபவர் / GSTIN',
        'Gross Amount': 'மொத்த தொகை',
        'Add Purchase Invoice': 'கொள்முதல் விலைப்பட்டியலைச் சேர்',
        'Record stock procurement and automatically increment inventory counts.': 'இருப்பு கொள்முதலைப் பதிவுசெய்து தானாகவே சரக்கு எண்ணிக்கையை அதிகரிக்கவும்.',
        'Supplier Vendor': 'சப்ளையர் விற்பனையாளர்',
        'Bill Reference #': 'பில் குறிப்பு எண் #',
        'Procurement Mode': 'கொள்முதல் முறை',
        'Procured Product': 'கொள்முதல் செய்யப்பட்ட தயாரிப்பு',
        'Unit Cost (₹)': 'அலகு செலவு (₹)',
        'Quantity': 'அளவு',
        'Gross Outflow Total': 'மொத்த செலவுத் தொகை',
        'Post Procurement Invoice': 'கொள்முதல் விலைப்பட்டியலைச் சமர்ப்பி',

        // Periodical Analytics Page
        'Monthly Sales': 'மாதாந்திர விற்பனை',
        'Quarterly Sales': 'காலாண்டு விற்பனை',
        'Yearly Sales': 'ஆண்டிற்குரிய விற்பனை',
        'Print PDF Report': 'PDF அறிக்கையை அச்சிடு',
        'Monthly Revenue Velocity': 'மாதாந்திர வருவாய் வேகம்',
        'Period-over-period gross billing performance': 'காலத்திற்குரிய மொத்த பில்லிங் செயல்திறன்',
        'Historical Monthly Aggregates': 'வரலாற்று மாதாந்திர விவரங்கள்',
        'Billing Period': 'பில்லிங் காலம்',
        'Invoice Volumes': 'விலைப்பட்டியல் அளவுகள்',
        'Average Order Size (AOV)': 'சராசரி ஆர்டர் மதிப்பு (AOV)',
        'Total Value Collected': 'வசூலிக்கப்பட்ட மொத்த மதிப்பு',
        'Historical Quarterly Aggregates': 'வரலாற்று காலாண்டு விவரங்கள்',
        'Historical Annual Aggregates': 'வரலாற்று ஆண்டு விவரங்கள்',
        'Billing Year': 'பில்லிங் ஆண்டு',

        // Tax & Profit Reporter Page
        'Gross Revenue': 'மொத்த வருவாய்',
        'Turnover Pool': 'விற்பனைத் தொகுப்பு',
        'Operating Cost': 'இயக்கச் செலவு',
        'GST Collected': 'GST வசூலிக்கப்பட்டது',
        'Outward Liability': 'வெளிப்புறப் பொறுப்பு',
        'Net Profit Margin': 'நிகர லாப வரம்பு',
        'Net Retained Margin': 'நிகரத் தக்கவைக்கப்பட்ட லாபம்',
        'Revenue vs Operating Cost Velocity': 'வருவாய் மற்றும் இயக்கச் செலவு ஒப்பீடு',
        'Historical comparative cashflow trend matrix': 'வரலாற்று ஒப்பீட்டு பணப்புழக்கப் போக்கு மேட்ரிக்ஸ்',
        'Sales': 'விற்பனை',
        'Cost': 'செலவு',
        'Comprehensive Periodic Profit & Tax Grid': 'விரிவான காலமுறை லாப மற்றும் வரி விவரம்',
        'Print': 'அச்சிடு',
        'Fiscal Month': 'நிதியாண்டு மாதம்',
        'Gross Sales (Turnover)': 'மொத்த விற்பனை (விற்றுமுதல்)',
        'Outward Tax (GST)': 'வெளிப்புற வரி (GST)',
        'Operating Expenses': 'இயக்கச் செலவுகள்',
        'Retained Net Profit': 'தக்கவைக்கப்பட்ட நிகர லாபம்',
        'Profit Margin %': 'லாப வரம்பு %',

        // Festival Offers Page
        'Global Festival Offer Mode': 'ஒட்டுமொத்த திருவிழா சலுகை முறைமை',
        'When enabled, active offers will be automatically applied at the POS.': 'செயல்படுத்தப்படும்போது, செயலில் உள்ள சலுகைகள் POS-இல் தானாகவே பயன்படுத்தப்படும்.',
        'MODE ACTIVE': 'முறைமை செயலில் உள்ளது',
        'MODE INACTIVE': 'முறைமை செயலிழந்துள்ளது',
        'Available Offers': 'கிடைக்கக்கூடிய சலுகைகள்',
        'Create New Offer': 'புதிய சலுகையை உருவாக்கு',
        'All Products': 'அனைத்து தயாரிப்புகளும்',
        'Active Now': 'இப்போது செயலில் உள்ளது',
        'Scheduled / Expired': 'திட்டமிடப்பட்டது / காலாவதியானது',

        // Roles and general descriptions
        'Super Admin': 'தலைமை நிர்வாகி',
        'Admin': 'நிர்வாகி',
        'Cashier': 'காசாளர்',
        'Manager': 'மேலாளர்',

        // Months
        'January': 'ஜனவரி', 'February': 'பிப்ரவரி', 'March': 'மார்ச்', 'April': 'ஏப்ரல்',
        'May': 'மே', 'June': 'ஜூன்', 'July': 'ஜூலை', 'August': 'ஆகஸ்ட்',
        'September': 'செப்டம்பர்', 'October': 'அக்டோபர்', 'November': 'நவம்பர்', 'December': 'டிசம்பர்',
        'Jan': 'ஜன', 'Feb': 'பிப்', 'Mar': 'மார்', 'Apr': 'ஏப்', 'Jun': 'ஜூன்', 'Jul': 'ஜூலை', 'Aug': 'ஆக', 'Sep': 'செப்', 'Oct': 'அக்', 'Nov': 'நவ', 'Dec': 'டிச',

        // Insights / Intelligence App Additional Words Tamil
        'Settings': 'அமைப்புகள்',
        'Smart Insights & Predictions': 'புத்திசாலித்தனமான நுண்ணறிவு & கணிப்புகள்',
        'Shop Operations Intelligence': 'கடை செயல்பாடுகள் நுண்ணறிவு',
        'Real-time alerts, sales trajectory trends, inventory velocity, and demand forecasts.': 'நிகழ்நேர விழிப்பூட்டல்கள், விற்பனைப் போக்குகள், சரக்கு வேகம் மற்றும் தேவை கணிப்புகள்.',
        'Manage Batches': 'தொகுதிகளை நிர்வகி',
        'Operations Alert Feed': 'செயல்பாட்டு விழிப்பூட்டல் ஊட்டம்',
        'All operations are running smoothly. No active alerts found!': 'அனைத்து செயல்பாடுகளும் சீராக இயங்குகின்றன. செயலில் உள்ள விழிப்பூட்டல்கள் எதுவும் இல்லை!',
        'Sales Performance Trajectory': 'விற்பனை செயல்திறன் தடம்',
        'Total revenue collected this calendar month.': 'இந்த நடப்பு மாதத்தில் வசூலிக்கப்பட்ட மொத்த வருவாய்.',
        'Last Month': 'கடந்த மாதம்',
        'Stable': 'நிலையானது',
        'Top Selling Items': 'அதிகம் விற்பனையாகும் பொருட்கள்',
        'No sales recorded in the last 30 days.': 'கடந்த 30 நாட்களில் விற்பனை எதுவும் பதிவு செய்யப்படவில்லை.',
        'Slow-Moving Stock': 'மெதுவாக நகரும் இருப்பு',
        'No slow-moving products. Inventory moving quickly!': 'மெதுவாக நகரும் தயாரிப்புகள் எதுவும் இல்லை. சரக்கு வேகமாக நகர்கிறது!',
        'Dead Stock Alerts': 'தேக்கமடைந்த இருப்பு விழிப்பூட்டல்கள்',
        'No dead stock recorded. Healthy product cycle.': 'தேக்கமடைந்த இருப்பு எதுவும் இல்லை. ஆரோக்கியமான தயாரிப்பு சுழற்சி.',
        'Demand Forecast & Restocking Guide': 'தேவை கணிப்பு & மறுமதிப்பீட்டு வழிகாட்டி',
        'Product Name': 'தயாரிப்பு பெயர்',
        'Avg Daily Sales': 'சராசரி தினசரி விற்பனை',
        'Expected next Week': 'அடுத்த வாரம் எதிர்பார்க்கப்படுகிறது',
        'Expected next Month': 'அடுத்த மாதம் எதிர்பார்க்கப்படுகிறது',
        'Current Stock': 'தற்போதைய இருப்பு',
        'Suggested Restock': 'பரிந்துரைக்கப்பட்ட மறுமதிப்பீடு',
        'Demand Tag': 'தேவை குறிச்சொல்',
        'No physical products found in the catalog to forecast demand.': 'தேவையை கணிக்க இருப்புப் பட்டியலில் உடல் தயாரிப்புகள் எதுவும் இல்லை.',
        'Actual vs. Forecasted Weekly Demand Trend': 'உண்மையான மற்றும் கணிக்கப்பட்ட வாராந்திர தேவைப் போக்கு',
        'Actual Weekly Demand': 'உண்மையான வாராந்திர தேவை',
        'Forecasted Weekly Demand': 'கணிக்கப்பட்ட வாராந்திர தேவை',
        'Current Week': 'நடப்பு வாரம்',
        'Sufficient': 'போதுமானது',
        'High Velocity': 'அதிவேகம்',
        'Normal': 'சாதாரணமானது',
        'Stock depletion alert': 'இருப்பு குறைப்பு விழிப்பூட்டல்',
        'Low stock warning': 'குறைந்த இருப்பு எச்சரிக்கை',
        'Expired inventory': 'காலாவதியான இருப்பு',
        'Expiry warning': 'காலாவதி எச்சரிக்கை',
        'Sales performance warning': 'விற்பனை செயல்திறன் எச்சரிக்கை',
        'Smart Insights & Forecasting | Retail Billing': 'புத்திசாலித்தனமான நுண்ணறிவு & கணிப்பு | சில்லறை பில்லிங்',
        'Weekly Demand Trend': 'வாராந்திர தேவைப் போக்கு',
        'Weekly Demand': 'வாராந்திர தேவை',
        'Sold': 'விற்கப்பட்டது',
        'Sold (30d)': 'விற்கப்பட்டது (30நாட்கள்)',
        'Stock:': 'இருப்பு:',
        'Value:': 'மதிப்பு:',
        'Batch & Expiry Management | Retail Billing': 'தொகுதி & காலாவதி மேலாண்மை | சில்லறை பில்லிங்',
        'Batch & Expiry Tracking': 'தொகுதி & காலாவதி கண்காணிப்பு',
        'Active Batches': 'செயலில் உள்ள தொகுதிகள்',
        'Expired Batches': 'காலாவதியான தொகுதிகள்',
        'Expiring Soon': 'விரைவில் காலாவதியாகிறது',
        'Add New Batch': 'புதிய தொகுதியைச் சேர்',
        'Search batch number or SKU...': 'தொகுதி எண் அல்லது SKU மூலம் தேடு...',
        'Pricing and checkout automatically select oldest unexpired batches first.': 'பில்லிங் மற்றும் செக்அவுட் தானாகவே பழமையான காலாவதியாகாத தொகுதிகளை முதலில் தேர்ந்தெடுக்கும்.',
        'Batch Number': 'தொகுதி எண்',
        'Mfg Date': 'தயாரிப்பு தேதி',
        'Expiry Date': 'காலாவதி தேதி',
        'Sold Out': 'முழுவதும் விற்கப்பட்டது',
        'Healthy': 'ஆரோக்கியமானது',
        'Delete Batch': 'தொகுதியை நீக்கு',
        'Are you sure you want to remove batch': 'தொகுதியை நீக்க விரும்புகிறீர்களா',
        'This will adjust the product\'s overall stock quantity accordingly.': 'இது தயாரிப்பின் மொத்த இருப்பு அளவை அதற்கேற்ப சரிசெய்யும்.',
        'Register Inventory Batch': 'சரக்கு தொகுதியை பதிவு செய்',
        'Select Product': 'தயாரிப்பைத் தேர்ந்தெடு',
        '-- Select Product --': '-- தயாரிப்பைத் தேர்ந்தெடு --',
        'Mfg Date (Optional)': 'தயாரிப்பு தேதி (விருப்பத்தேர்வு)',
        'Initial Batch Stock Quantity': 'ஆரம்ப தொகுதி இருப்பு அளவு',
        'Save Batch': 'தொகுதியைச் சேமி',
        'No batches currently loaded. Register a batch during purchase entries or click "Add New Batch".': 'தற்போது தொகுதிகள் எதுவும் இல்லை. கொள்முதல் பதிவுகளின் போது தொகுதியை பதிவு செய்யவும் அல்லது "புதிய தொகுதியைச் சேர்" என்பதைக் கிளிக் செய்யவும்.',
        'Intelligence Settings | Retail Billing': 'நுண்ணறிவு அமைப்புகள் | சில்லறை பில்லிங்',
        'Intelligence & Dynamic Pricing Settings': 'நுண்ணறிவு & மாறும் விலை அமைப்புகள்',
        'Advanced Control Panel': 'மேம்பட்ட கட்டுப்பாட்டு பலகை',
        'Enable features, modify alert thresholds, and customize dynamic pricing rules.': 'அம்சங்களைச் செயல்படுத்தவும், எச்சரிக்கை வரம்புகளை மாற்றவும் மற்றும் மாறும் விலை விதிகளைத் தனிப்பயனாக்கவும்.',
        'Email Alert Digest Now': 'இப்போது மின்னஞ்சல் எச்சரிக்கை சுருக்கத்தை அனுப்பு',
        'Save Configurations': 'அமைப்புகளைச் சேமி',
        'Active Modules': 'செயலில் உள்ள தொகுதிகள்',
        'Calculates average daily sales velocity, predicts product stock-out dates, and warns about dead stock.': 'தினசரி சராசரி விற்பனை வேகத்தைக் கணக்கிடுகிறது, தயாரிப்பு இருப்பு காலியாகும் தேதிகளைக் கணித்து, தேக்கமடைந்த இருப்பைப் பற்றி எச்சரிக்கிறது.',
        'Demand Forecasting': 'தேவை கணிப்பு',
        'Predicts sales for next week and next month using historical sales data and weighted trends, then suggests restocking amounts.': 'வரலாற்று விற்பனை தரவு மற்றும் எடையுள்ள போக்குகளைப் பயன்படுத்தி அடுத்த வாரம் மற்றும் அடுத்த மாதத்திற்கான விற்பனையைக் கணிக்கிறது, பின்னர் இருப்பு நிரப்புதல் அளவுகளைப் பரிந்துரைக்கிறது.',
        'Dynamic Pricing System': 'மாறும் விலை முறைமை',
        'Automatically adjusts prices in the POS catalog based on low stock quantities, high sales demand levels, and near-expiry clearance rules.': 'குறைந்த இருப்பு அளவுகள், அதிக விற்பனைத் தேவை நிலைகள் மற்றும் காலாவதியாகும் நிலை ஆகியவற்றின் அடிப்படையில் POS பட்டியலில் விலைகளை தானாகவே சரிசெய்கிறது.',
        'Operation Thresholds': 'செயல்பாட்டு வரம்புகள்',
        'Low Stock Threshold': 'குறைந்த இருப்பு வரம்பு',
        'Alerts dashboard and triggers low stock price markup when stock drops below this value.': 'இருப்பு இந்த மதிப்புக்கு கீழே குறையும் போது கட்டுப்பாட்டு பலகையை எச்சரிக்கிறது மற்றும் குறைந்த இருப்பு விலை உயர்வை இயக்குகிறது.',
        'Expiry Alert Threshold (Days)': 'காலாவதி எச்சரிக்கை வரம்பு (நாட்கள்)',
        'Generates warning alerts and applies clearance discount rules when a batch is within this expiry window.': 'ஒரு தொகுதி இந்த காலாவதி சாளரத்திற்குள் இருக்கும்போது எச்சரிக்கைகளை உருவாக்குகிறது மற்றும் தள்ளுபடி விதிகளைப் பயன்படுத்துகிறது.',
        'Dynamic Pricing Rules (%)': 'மாறும் விலை விதிகள் (%)',
        'Increases pricing by this percentage when product stock is below your low stock threshold.': 'தயாரிப்பு இருப்பு உங்கள் குறைந்த இருப்பு வரம்பிற்கு கீழே இருக்கும்போது இந்த சதவீதத்தால் விலையை அதிகரிக்கிறது.',
        'Increases base price when average sales exceed 1.5 units per day over the last 7 days.': 'கடந்த 7 நாட்களில் சராசரி விற்பனை ஒரு நாளைக்கு 1.5 அலகுகளைத் தாண்டும்போது அடிப்படை விலையை அதிகரிக்கிறது.',
        'Deducts this percentage from standard pricing when the active stock batch is expiring soon.': 'செயலில் உள்ள இருப்பு தொகுதி விரைவில் காலாவதியாகும் போது நிலையான விலையிலிருந்து இந்த சதவீதத்தைக் கழிக்கிறது.',
        'Admin (Shop Owner)': 'நிர்வாகி (கடை உரிமையாளர்)',
        'SHOP OWNER': 'கடை உரிமையாளர்',
        'Insights': 'நுண்ணறிவு',
        'Batches': 'தொகுதிகள்',
        'units': 'அலகுகள்',
        'Units': 'அலகுகள்',

        // Plans & Subscriptions / Super Admin
        'Manage Subscription Plans': 'சந்தா திட்டங்களை நிர்வகி',
        'Plans & Tiers Command Center': 'திட்டங்கள் கட்டுப்பாட்டு மையம்',
        'Super Admin Console': 'தலைமை நிர்வாக கன்சோல்',
        'Subscription Plans': 'சந்தா திட்டங்கள்',
        'Create, modify, and delete subscription tiers. Dynamic changes will apply immediately to new and renewing businesses.': 'சந்தா திட்டங்களை உருவாக்கவும், மாற்றவும் மற்றும் நீக்கவும். மாற்றங்கள் உடனடியாக புதிய மற்றும் புதுப்பிக்கும் வணிகங்களுக்குப் பொருந்தும்.',
        'Add New Plan': 'புதிய திட்டத்தைச் சேர்',
        'Create Plan': 'திட்டத்தை உருவாக்கு',
        'No Plans Created': 'திட்டங்கள் எதுவும் உருவாக்கப்படவில்லை',
        'Create your first subscription tier with custom feature flags.': 'தனிப்பயன் அம்சக் கொடிகளுடன் உங்கள் முதல் சந்தா திட்டத்தை உருவாக்கவும்.',
        'Edit Details': 'விவரங்களைத் திருத்து',
        'Delete Plan': 'திட்டத்தை நீக்கு',
        'Are you sure you want to delete this plan? This operation cannot be undone.': 'இந்த திட்டத்தை நிச்சயமாக நீக்க விரும்புகிறீர்களா? இந்த செயலை செயல்தவிர்க்க முடியாது.',
        'No description provided for this plan.': 'இந்த திட்டத்திற்கு விளக்கம் எதுவும் வழங்கப்படவில்லை.',

        // Plan Names, Badges & Categories
        'Starter Outlet': 'தொடக்க விற்பனையகம்',
        'Growing Retail': 'வளரும் சில்லறை வணிகம்',
        'Most Popular Choice': 'மிகவும் பிரபலமான தேர்வு',
        'AI & Multi-Lane Enterprise': 'AI & பல கவுண்டர் நிறுவனம்',
        'Custom Tier': 'தனிப்பயன் திட்டம்',
        'Basic Tier': 'அடிப்படை திட்டம்',
        'Standard Tier': 'நிலையான திட்டம்',
        'Premium Tier': 'பிரீமியம் திட்டம்',
        'Basic': 'அடிப்படை',
        'Standard': 'நிலையான',
        'Premium': 'பிரீமியம்',

        // Plan Descriptions
        'Essential point of sale & inventory for single-counter stores.': 'ஒற்றை கவுண்டர் கடைகளுக்கான அத்தியாவசிய பில்லிங் மற்றும் இருப்பு மேலாண்மை.',
        'Complete inventory automation, FIFO batches, and statutory GST reports.': 'முழுமையான சரக்கு ஆட்டோமேஷன், FIFO தொகுதிகள் மற்றும் சட்டப்பூர்வ GST அறிக்கைகள்.',
        'Prophet AI demand forecasting, dynamic pricing, and hands-free voice querying.': 'Prophet AI தேவை கணிப்பு, மாறும் விலை நிர்ணயம் மற்றும் குரல் கட்டளைகள்.',
        'Essential features for small shops. Includes core billing, simple inventory, and basic dashboard analytics.': 'சிறிய கடைகளுக்கான அத்தியாவசிய அம்சங்கள். அடிப்படை பில்லிங், எளிய இருப்பு மற்றும் டாஷ்போர்டு பகுப்பாய்வு ஆகியவற்றை உள்ளடக்கியது.',
        'Perfect for growing businesses. Adds supplier management, purchase orders, batch & expiry tracking, festival offers, and advanced reports.': 'வளரும் வணிகங்களுக்கு ஏற்றது. சப்ளையர் மேலாண்மை, கொள்முதல் ஆர்டர்கள், தொகுதி & காலாவதி கண்காணிப்பு, பண்டிகை சலுகைகள் மற்றும் மேம்பட்ட அறிக்கைகளைச் சேர்க்கிறது.',
        'The complete intelligent store solution. Unlocks all features including Smart AI Insights, Demand Forecasting, Dynamic Auto-Pricing, and unlimited cashier accounts.': 'முழுமையான நுண்ணறிவு அங்காடி தீர்வு. ஸ்மார்ட் AI நுண்ணறிவு, தேவை கணிப்பு, தானியங்கி விலை நிர்ணயம் மற்றும் வரம்பற்ற காசாளர் கணக்குகள் ஆகியவற்றைத் திறக்கிறது.',

        // Plan Features & Durations (Exact matches from the user image)
        'Cashier Limit': 'காசாளர் வரம்பு',
        'Festival Offers': 'பண்டிகை சலுகைகள்',
        'Batch Tracking': 'தொகுதி கண்காணிப்பு',
        'Advanced Reports': 'மேம்பட்ட அறிக்கைகள்',
        'Smart Insights (AI)': 'ஸ்மார்ட் நுண்ணறிவு (AI)',
        'Smart Insights': 'ஸ்மார்ட் நுண்ணறிவு',
        'Demand Forecasting': 'தேவை கணிப்பு',
        'Dynamic Pricing': 'மாறும் விலை நிர்ணயம்',
        'Unlimited Cashiers & Checkout Lanes': 'வரம்பற்ற காசாளர்கள் & கவுண்டர்கள்',
        'Unlimited Cashiers': 'வரம்பற்ற காசாளர்கள்',
        'Unlimited': 'வரம்பற்றது',
        '3 Months': '3 மாதங்கள்',
        '6 Months': '6 மாதங்கள்',
        '1 Year': '1 வருடம்',
        '3 mos': '3 மாதங்கள்',
        '6 mos': '6 மாதங்கள்',
        '1 yr': '1 வருடம்',
        'Approx. ₹400 / mo': 'தோராயமாக ₹400 / மாதம்',
        'Approx. ₹900 / mo': 'தோராயமாக ₹900 / மாதம்',
        'Approx. ₹1,800 / mo': 'தோராயமாக ₹1,800 / மாதம்',
        'Approx. ₹366 / mo': 'தோராயமாக ₹366 / மாதம்',
        'Approx. ₹833 / mo': 'தோராயமாக ₹833 / மாதம்',
        'Approx. ₹1,666 / mo': 'தோராயமாக ₹1,666 / மாதம்',
        'Approx. ₹333 / mo': 'தோராயமாக ₹333 / மாதம்',
        'Approx. ₹750 / mo': 'தோராயமாக ₹750 / மாதம்',
        'Approx. ₹1,500 / mo': 'தோராயமாக ₹1,500 / மாதம்',

        // Single component words (to prevent untranslated fragments if mixed)
        'Limit': 'வரம்பு',
        'Festival': 'பண்டிகை',
        'Tracking': 'கண்காணிப்பு',
        'Advanced': 'மேம்பட்ட',
        'Reports': 'அறிக்கைகள்',
        'Smart': 'ஸ்மார்ட்',
        'Pricing': 'விலை நிர்ணயம்',
        'Dynamic': 'மாறும்',
        'Forecasting': 'கணிப்பு',
        'Tier': 'அடுக்கு',
        'Tiers': 'அடுக்குகள்',
        'Plan': 'திட்டம்',
        'Plans': 'திட்டங்கள்',
        'Month': 'மாதம்',
        'Months': 'மாதங்கள்',
        'Year': 'வருடம்',
        'Years': 'வருடங்கள்',
        'Super Admin': 'தலைமை நிர்வாகி',
        'Command Center': 'கட்டுப்பாட்டு மையம்',

        // Plan Form Page
        'Define pricing details and configure permitted module locks.': 'விலை விவரங்களை வரையறுத்து அனுமதிக்கப்பட்ட தொகுதி பூட்டுகளை உள்ளமைக்கவும்.',
        'Plan Name': 'திட்டத்தின் பெயர்',
        'Max Cashier Accounts': 'அதிகபட்ச காசாளர் கணக்குகள்',
        'Use -1 for Unlimited': 'வரம்பற்றதற்கு -1 ஐப் பயன்படுத்தவும்',
        'Price for 3 Months (INR)': '3 மாதங்களுக்கான விலை (ரூபாய்)',
        'Price for 6 Months (INR)': '6 மாதங்களுக்கான விலை (ரூபாய்)',
        'Price for 1 Year (INR)': '1 வருடத்திற்கான விலை (ரூபாய்)',
        'Plan Description': 'திட்ட விளக்கம்',
        'Features Configuration': 'அம்சங்கள் உள்ளமைவு',
        'Festival Offers module': 'பண்டிகை சலுகைகள் தொகுதி',
        'Enable promotional/seasonal discounts.': 'விளம்பர/பருவகால தள்ளுபடிகளை இயக்கவும்.',
        'Track inventories by batch numbers & expiry warnings.': 'தொகுதி எண்கள் மற்றும் காலாவதி எச்சரிக்கைகள் மூலம் சரக்குகளைக் கண்காணிக்கவும்.',
        'Save Plan Configuration': 'திட்ட உள்ளமைவைச் சேமி',
        'Save Subscription Plan': 'சந்தா திட்டத்தைச் சேமி',
        'Dynamic pricing': 'மாறும் விலை நிர்ணயம்',
        'Unlocks financial vectors, taxes & profit summary.': 'நிதி நிலைகள், வரிகள் மற்றும் லாபச் சுருக்கத்தைத் திறக்கிறது.',
        'Unlock intelligent AI recommendation panel.': 'நுண்ணறிவு AI பரிந்துரை பலகையைத் திறக்கிறது.',
        'AI predictions for products & inventories.': 'தயாரிப்புகள் மற்றும் சரக்குகளுக்கான AI கணிப்புகள்.',
        'Automate retail pricing thresholds.': 'சில்லறை விலை வரம்புகளை தானியக்கமாக்குங்கள்.',
        'Back to Plans': 'திட்டங்களுக்குத் திரும்பு',

        // Super Admin Dashboard / Command Center Elements
        'Super Admin Control': 'தலைமை நிர்வாகி கட்டுப்பாடு',
        'SUPER ADMIN CONTROL': 'தலைமை நிர்வாகி கட்டுப்பாடு',
        'System Overview': 'கணினி மேலோட்டம்',
        'Manage active businesses, grant/revoke licenses, configure modules, and view system-wide performance metrics.': 'செயலில் உள்ள வணிகங்களை நிர்வகித்தல், உரிமங்களை வழங்குதல்/திரும்பப் பெறுதல், தொகுதிகளை உள்ளமைத்தல் மற்றும் கணினி அளவிலான செயல்திறன் அளவீடுகளைக் காண்க.',
        'Add New Business': 'புதிய வணிகத்தைச் சேர்',
        '+ Add New Business': '+ புதிய வணிகத்தைச் சேர்',
        'Total Businesses': 'மொத்த வணிகங்கள்',
        'Active Licenses': 'செயலில் உள்ள உரிமங்கள்',
        'System Total Billing': 'மொத்த கணினி பில்லிங்',
        'Subscription Revenue': 'சந்தா வருவாய்',
        'Business Register': 'வணிகப் பதிவுப் புத்தகம்',
        'Shop/Business Name': 'கடை / வணிகப் பெயர்',
        'SHOP/BUSINESS NAME': 'கடை / வணிகப் பெயர்',
        'Owner & Contacts': 'உரிமையாளர் & தொடர்புகள்',
        'OWNER & CONTACTS': 'உரிமையாளர் & தொடர்புகள்',
        'Active Plan / Expiry': 'செயலில் உள்ள திட்டம் / காலாவதி',
        'Active Plan': 'செயலில் உள்ள திட்டம்',
        'Volume / Rev': 'அளவு / வருவாய்',
        'VOLUME / REV': 'அளவு / வருவாய்',
        'Volume': 'அளவு',
        'Rev': 'வருவாய்',
        'GSTIN:': 'GSTIN:',
        'Expires:': 'காலாவதியாகிறது:',
        'Invoices': 'விலைப்பட்டியல்கள்',
        '0 Invoices': '0 விலைப்பட்டியல்கள்',
        'Block': 'முடக்கு',
        'Unblock': 'செயல்படுத்து',
        'Lifetime / None': 'வாழ்நாள் / எதுவுமில்லை',
        'Lifetime': 'வாழ்நாள்',
        'None': 'எதுவுமில்லை',
        'Unknown': 'தெரியவில்லை',
        'No Plan': 'திட்டம் இல்லை',
        'New Payment Received!': 'புதிய கட்டணம் பெறப்பட்டது!',
        'ago': 'முன்பு',
        'Subscription Payments History': 'சந்தா கட்டண வரலாறு',
        'Payment / UPI Details': 'கட்டணம் / UPI விவரங்கள்',
        'No UTR submitted': 'UTR சமர்ப்பிக்கப்படவில்லை',
        'Success': 'வெற்றி',
        'Failed': 'தோல்வி',
        'Pending': 'நிலுவையில் உள்ளது',
        'Approve': 'அங்கீகரி',
        'Reject': 'நிராகரி',
        'No businesses registered in the network.': 'நெட்வொர்க்கில் எந்த வணிகங்களும் பதிவு செய்யப்படவில்லை.',
        'No subscription payment records found.': 'சந்தா கட்டணப் பதிவுகள் எதுவும் இல்லை.',
        'Add Business & Admin Account': 'வணிகம் & நிர்வாகக் கணக்கைச் சேர்',
        'Edit Business Details': 'வணிக விவரங்களைத் திருத்து',
        'Business Name': 'வணிகப் பெயர்',
        'Owner Name': 'உரிமையாளர் பெயர்',
        'Business Address': 'வணிக முகவரி',
        'Business Logo': 'வணிக லோகோ',
        'Admin Credentials': 'நிர்வாகி நற்சான்றிதழ்கள்',
        'Register Business': 'வணிகத்தைப் பதிவு செய்',
        'Save Changes': 'மாற்றங்களைச் சேமி',
        'Corporate Email': 'நிறுவன மின்னஞ்சல்',
        'Business Email Address': 'வணிக மின்னஞ்சல் முகவரி',
        'No logo configured': 'லோகோ கட்டமைக்கப்படவில்லை',

        // Single Word Fallbacks
        'Total': 'மொத்தம்',
        'Businesses': 'வணிகங்கள்',
        'Business': 'வணிகம்',
        'System': 'கணினி',
        'Billing': 'பில்லிங்',
        'Revenue': 'வருவாய்',
        'Register': 'பதிவேடு',
        'Shop': 'கடை',
        'Owner': 'உரிமையாளர்',
        'Contacts': 'தொடர்புகள்',
        'Expiry': 'காலாவதி',
        'EXPIRY': 'காலாவதி',
        'Expires': 'காலாவதியாகிறது',
        'Invoice': 'விலைப்பட்டியல்',
        'Control': 'கட்டுப்பாடு',
        'CONTROL': 'கட்டுப்பாடு',
        'Licenses': 'உரிமங்கள்',
        'License': 'உரிமம்',
        'Blocked': 'முடக்கப்பட்டது',
        'ACTIVE PLAN / EXPIRY': 'செயலில் உள்ள திட்டம் / காலாவதி',
        'ACTIVE PLAN': 'செயலில் உள்ள திட்டம்',
        'STATUS': 'நிலை',
        'ACTIONS': 'செயல்கள்',
        'Demand Forecast': 'தேவை கணிப்பு',
        'Cashiers': 'காசாளர்கள்',
        'Demo Requests': 'டெமோ கோரிக்கைகள்',
        'Pending Demo Requests': 'நிலுவையில் உள்ள டெமோ கோரிக்கைகள்',
        'Processed Requests Log': 'செயலாக்கப்பட்ட கோரிக்கைகள் பதிவு',
        'Review, approve, or decline incoming trial requests. Approving a request creates the business and tenant user with a 3-day Premium subscription.': 'உள்வரும் சோதனை கோரிக்கைகளை மதிப்பாய்வு செய்யவும், அங்கீகரிக்கவும் அல்லது நிராகரிக்கவும். ஒரு கோரிக்கையை அங்கீகரிப்பது 3 நாள் பிரீமியம் சந்தாவுடன் வணிகம் மற்றும் பயனரை உருவாக்குகிறது.',
        'Approve (3 Days)': 'அங்கீகரி (3 நாட்கள்)',
        'Approved': 'அங்கீகரிக்கப்பட்டது',
        'Decline': 'நிராகரி',
        'Declined': 'நிராகரிக்கப்பட்டது',
        'Date Requested': 'கோரப்பட்ட தேதி',
        'Date Processed': 'செயலாக்கப்பட்ட தேதி',
        'Proposed Business': 'முன்மொழியப்பட்ட வணிகம்',
        'Business / Owner': 'வணிகம் / உரிமையாளர்',
        'Desired Credentials': 'விரும்பிய உள்நுழைவு விவரங்கள்',
        'Access Provisioning': 'அணுகல் வழங்குதல்',
        'No pending demo requests at this moment.': 'இந்த நேரத்தில் நிலுவையில் உள்ள டெமோ கோரிக்கைகள் எதுவும் இல்லை.',
        'No historical requests found.': 'வரலாற்று கோரிக்கைகள் எதுவும் கிடைக்கவில்லை.',
        'Current Plan:': 'தற்போதைய திட்டம்:',
        'Current Plan': 'தற்போதைய திட்டம்',
        'Select Your New Plan': 'உங்கள் புதிய திட்டத்தைத் தேர்ந்தெடுக்கவும்',
        'Renew Current Plan': 'தற்போதைய திட்டத்தைப் புதுப்பிக்கவும்',
        'Choose & Pay': 'தேர்ந்தெடுத்து செலுத்தவும்',
        '1 Year (12m)': '1 ஆண்டு (12 மாதங்கள்)',
        'Duration: 3 Months': 'கால அளவு: 3 மாதங்கள்',
        'Duration:': 'கால அளவு:',
        'Duration': 'கால அளவு',
        'Amount': 'தொகை',
        'Expires on:': 'காலாவதியாகும் நாள்:',
        'Paid amount:': 'செலுத்தப்பட்ட தொகை:',
        'Approx.': 'சுமார்',
        '/ mo': '/ மாதம்',
        'Buyer GSTIN': 'வாங்குபவர் GSTIN',

        // Forgot Password & Security Settings
        'Forgot Password?': 'கடவுச்சொல்லை மறந்துவிட்டீர்களா?',
        'Forgot Password': 'கடவுச்சொல்லை மறந்துவிட்டீர்களா',
        'Reset Password': 'கடவுச்சொல்லை மீட்டமைக்கவும்',
        'Password Recovery': 'கடவுச்சொல் மீட்பு',
        'Six-Digit Verification Code': 'ஆறு இலக்க சரிபார்ப்புக் குறியீடு',
        '6-Digit Verification Code': '6-இலக்க சரிபார்ப்புக் குறியீடு',
        'Security Question & Answer': 'பாதுகாப்புக் கேள்வி & பதில்',
        'Security Question': 'பாதுகாப்புக் கேள்வி',
        'Security Answer': 'பாதுகாப்புப் பதில்',
        'Choose Recovery Method': 'மீட்பு முறையைத் தேர்ந்தெடுக்கவும்',
        'Method 1: 6-Digit OTP Code': 'முறை 1: 6-இலக்க OTP குறியீடு',
        'Method 2: Preconfigured Security Question': 'முறை 2: முன்கூட்டியே அமைக்கப்பட்ட பாதுகாப்புக் கேள்வி',
        'Send 6-Digit Code': '6-இலக்க குறியீட்டை அனுப்பு',
        'Verify Code & Reset Password': 'குறியீட்டைச் சரிபார்த்து கடவுச்சொல்லை மீட்டமை',
        'Verify Answer & Reset Password': 'பதிலைச் சரிபார்த்து கடவுச்சொல்லை மீட்டமை',
        'Enter 6-Digit Code': '6-இலக்க குறியீட்டை உள்ளிடவும்',
        'Enter Your Security Answer': 'உங்கள் பாதுகாப்புப் பதிலை உள்ளிடவும்',
        'New Password': 'புதிய கடவுச்சொல்',
        'Confirm New Password': 'புதிய கடவுச்சொல்லை உறுதிப்படுத்தவும்',
        'Update Password': 'கடவுச்சொல்லைப் புதுப்பிக்கவும்',
        'Password reset successful! You can now log in.': 'கடவுச்சொல் வெற்றிகரமாக மீட்டமைக்கப்பட்டது! நீங்கள் இப்போது உள்நுழையலாம்.',
        'Security Settings': 'பாதுகாப்பு அமைப்புகள்',
        'Preconfigure Security Question': 'பாதுகாப்புக் கேள்வியை முன்கூட்டியே உள்ளமைக்கவும்',
        'Configure your personal security question to recover your account if you forget your password.': 'உங்கள் கடவுச்சொல்லை மறந்துவிட்டால் கணக்கை மீட்டெடுக்க உங்கள் தனிப்பட்ட பாதுகாப்புக் கேள்வியை உள்ளமைக்கவும்.',
        'Select a question...': 'ஒரு கேள்வியைத் தேர்ந்தெடுக்கவும்...',
        'What was the name of your first school?': 'உங்கள் முதல் பள்ளியின் பெயர் என்ன?',
        'What city was your business or birth place?': 'உங்கள் வணிகம் அல்லது பிறந்த ஊர் எது?',
        'What is your mother\'s maiden name?': 'உங்கள் தாயின் முதல் பெயர் என்ன?',
        'What was your childhood nickname?': 'உங்கள் குழந்தை பருவ செல்லப்பெயர் என்ன?',
        'What was the name of your first pet?': 'உங்கள் முதல் செல்லப்பிராணியின் பெயர் என்ன?',
        'Custom Question': 'தனிப்பயன் கேள்வி',
        'Your Secret Answer': 'உங்கள் இரகசிய பதில்',
        'Save Security Settings': 'பாதுகாப்பு அமைப்புகளைச் சேமி',
        'Security question configured successfully.': 'பாதுகாப்புக் கேள்வி வெற்றிகரமாக உள்ளமைக்கப்பட்டது.',

        // Complete UI Coverage (Login, Forgot Password, Base, Modals, Billing, Reports, Inventory, Intelligence)
        'Login | Zenelait Infotech Billing': 'உள்நுழைவு | ஜெனிலைட் இன்ஃபோடெக் பில்லிங்',
        'Password Recovery | Zenelait Infotech Billing': 'கடவுச்சொல் மீட்பு | ஜெனிலைட் இன்ஃபோடெக் பில்லிங்',
        'Unlock Secure': 'பாதுகாப்பான',
        'Access Denied: Verified credentials mismatch.': 'அணுகல் மறுக்கப்பட்டது: சரிபார்க்கப்பட்ட சான்றுகள் பொருந்தவில்லை.',
        'Access Denied': 'அணுகல் மறுக்கப்பட்டது',
        'Access': 'அணுகல்',
        'Demo Reqs': 'டெமோ கோரிக்கைகள்',
        'Alerts & Notifications': 'எச்சரிக்கைகள் & அறிவிப்புகள்',
        'Clear All': 'அனைத்தையும் அழி',
        'View Smart Insights Dashboard': 'ஸ்மார்ட் நுண்ணறிவு முகப்பு பலகையைக் காண்க',
        'RetailPos AI Assistant': 'ரீடெயில்பாஸ் AI உதவியாளர்',
        'Active Thread:': 'செயலில் உள்ள உரையாடல்:',
        '-- New Chat --': '-- புதிய உரையாடல் --',
        'I am your real-time': 'நான் உங்கள் நிகழ்நேர',
        'I can fetch live report statistics, query catalog stock, or check invoice status. Try clicking one of the quick options below!': 'நிகழ்நேர அறிக்கை புள்ளிவிவரங்கள், இருப்பு நிலவரம் அல்லது விலைப்பட்டியல் நிலையை உடனடியாகப் பெறலாம். கீழே உள்ள விரைவு விருப்பங்களில் ஒன்றைக் கிளிக் செய்யவும்!',
        'Ask about sales, stock, invoices...': 'விற்பனை, இருப்பு, விலைப்பட்டியல்கள் பற்றி கேளுங்கள்...',
        'AI is thinking...': 'AI சிந்திக்கிறது...',
        'Pending Demos': 'நிலுவை டெமோக்கள்',
        'Pending Payments': 'நிலுவை கட்டணங்கள்',
        'System Help': 'கணினி உதவி',
        "Today's Sales": 'இன்றைய விற்பனை',
        'Price Check': 'விலை சரிபார்ப்பு',
        'Top Sellers': 'சிறந்த விற்பனைகள்',
        'Last Month Report': 'கடந்த மாத அறிக்கை',
        'Restocking Guide': 'இருப்பு நிரப்பும் வழிகாட்டி',
        'Help': 'உதவி',
        'Hello': 'வணக்கம்',
        'Preconfigure recovery options for your account.': 'உங்கள் கணக்கிற்கான மீட்பு விருப்பங்களை முன்கூட்டியே உள்ளமைக்கவும்.',
        'Logged in as': 'உள்நுழைந்துள்ள பயனர்',
        'Recovery Email (for 6-digit code)': 'மீட்பு மின்னஞ்சல் (6-இலக்க குறியீட்டிற்கு)',
        'Recovery Email': 'மீட்பு மின்னஞ்சல்',
        'A 6-digit verification code will be sent to this email if you select Code recovery.': 'குறியீடு மீட்பு முறையைத் தேர்ந்தெடுத்தால் 6-இலக்க சரிபார்ப்புக் குறியீடு இந்த மின்னஞ்சலுக்கு அனுப்பப்படும்.',
        'Preconfigured Security Question': 'முன்கூட்டியே அமைத்த பாதுகாப்புக் கேள்வி',
        'Preconfigured Question': 'முன்கூட்டியே அமைத்த கேள்வி',
        'This answer will be required if you choose Question recovery.': 'கேள்வி மீட்பு முறையைத் தேர்ந்தெடுத்தால் இந்த பதில் தேவைப்படும்.',
        'Security Question & Answer are actively configured!': 'பாதுகாப்புக் கேள்வி மற்றும் பதில் செயலில் உள்ளமைக்கப்பட்டுள்ளன!',
        'Security Question is not configured yet. Set one up to enable instant self-service recovery!': 'பாதுகாப்புக் கேள்வி இன்னும் உள்ளமைக்கப்படவில்லை. உடனடி சுய-சேவை மீட்பை இயக்க ஒன்றை அமைக்கவும்!',
        'Enter or confirm your security question': 'உங்கள் பாதுகாப்புக் கேள்வியை உள்ளிடவும் அல்லது உறுதிப்படுத்தவும்',
        'Enter your secret answer': 'உங்கள் இரகசிய பதிலை உள்ளிடவும்',
        'e.g. employee@company.com': 'எ.கா. employee@company.com',
        'e.g., employee@company.com': 'எ.கா. employee@company.com',
        'e.g., store_cashier_1': 'எ.கா. store_cashier_1',
        'e.g. 123 Main St, Suite 400': 'எ.கா. 123 மெயின் ரோடு, சென்னை',
        'e.g. BATCH-2026-A': 'எ.கா. BATCH-2026-A',
        'e.g. Diwali Mega Sale': 'எ.கா. தீபாவளி மெகா தள்ளுபடி',
        'e.g. Wireless Mouse or Consultation Fees': 'எ.கா. வயர்லெஸ் மவுஸ் அல்லது சேவை கட்டணம்',
        'customer@example.com': 'customer@example.com',
        'buyer@example.com': 'buyer@example.com',
        'Full Name': 'முழுப் பெயர்',
        'Mobile': 'மொபைல்',
        '15-digit GSTIN': '15-இலக்க GSTIN',
        'Name': 'பெயர்',
        'Phone': 'தொலைபேசி',
        'No customers found. Customers can be added manually or automatically during billing.': 'வாடிக்கையாளர்கள் யாரும் இல்லை. பில்லிங் செய்யும் போது அல்லது கைமுறையாக வாடிக்கையாளர்களைச் சேர்க்கலாம்.',
        'Your Tax Invoice Summary': 'உங்கள் வரி விலைப்பட்டியல் சுருக்கம்',
        'Dear': 'அன்புள்ள',
        'Thank you for shopping at': 'பொருட்கள் வாங்கியமைக்கு நன்றி -',
        'Your transaction has been processed successfully. Please find a summary of your tax invoice details below.': 'உங்கள் பரிவர்த்தனை வெற்றிகரமாக முடிக்கப்பட்டது. உங்கள் வரி விலைப்பட்டியல் விவரங்களின் சுருக்கம் கீழே உள்ளது.',
        'Items Purchased': 'வாங்கிய பொருட்கள்',
        'Item Description': 'பொருளின் விவரம்',
        'Item / Description': 'பொருள் / விவரம்',
        'Item Name': 'பொருளின் பெயர்',
        'Qty': 'அளவு',
        'Subtotal (Excl. Tax):': 'கூட்டுத்தொகை (வரி இன்றி):',
        'Subtotal (Tax Excl.):': 'கூட்டுத்தொகை (வரி இன்றி):',
        'CGST (Central):': 'CGST (மத்திய வரி):',
        'SGST (State):': 'SGST (மாநில வரி):',
        'CGST (Central)': 'CGST (மத்திய வரி)',
        'SGST (State)': 'SGST (மாநில வரி)',
        'Discount': 'தள்ளுபடி',
        'Grand Total:': 'மொத்தத் தொகை:',
        'To view details, print, or download a PDF original invoice:': 'விவரங்களைப் பார்க்க, அச்சிட அல்லது PDF விலைப்பட்டியலைப் பதிவிறக்க:',
        'View Online Invoice': 'ஆன்லைன் விலைப்பட்டியலைப் பார்',
        'This is an automatically generated email billing notification. Please do not reply.': 'இது தானாக உருவாக்கப்பட்ட மின்னஞ்சல் பில்லிங் அறிவிப்பாகும். தயவுசெய்து பதிலளிக்க வேண்டாம்.',
        'All Products': 'அனைத்து தயாரிப்புகள்',
        'Selected Scope': 'தேர்ந்தெடுக்கப்பட்ட வரம்பு',
        'Priority (Higher = Priority)': 'முன்னுரிமை (அதிக எண் = அதிக முன்னுரிமை)',
        'Priority:': 'முன்னுரிமை:',
        'No offers created yet': 'இன்னும் சலுகைகள் எதுவும் உருவாக்கப்படவில்லை',
        'Start by creating your first festival discount offer.': 'உங்கள் முதல் பண்டிகை தள்ளுபடி சலுகையை உருவாக்கித் தொடங்கவும்.',
        '+ Create Offer Now': '+ இப்போது சலுகையை உருவாக்கு',
        'Value (e.g. 20)': 'மதிப்பு (எ.கா. 20)',
        'Offer Details': 'சலுகை விவரங்கள்',
        'Configure your seasonal discount parameters below.': 'உங்கள் பருவகால தள்ளுபடி அளவுருக்களைக் கீழே உள்ளமைக்கவும்.',
        'Offer Name': 'சலுகையின் பெயர்',
        'Discount Type': 'தள்ளுபடி வகை',
        'Percentage (%)': 'சதவீதம் (%)',
        'Fixed Amount (₹)': 'நிலையான தொகை (₹)',
        'Discount Value': 'தள்ளுபடி மதிப்பு',
        'Start Date': 'தொடக்கத் தேதி',
        'End Date': 'முடிவுத் தேதி',
        'Target Audience': 'இலக்குப் பொருட்கள்',
        'Choose which products this offer applies to.': 'இந்தச் சலுகை எந்தப் பொருட்களுக்குப் பொருந்தும் என்பதைத் தேர்ந்தெடுக்கவும்.',
        'Apply to All Products': 'அனைத்து தயாரிப்புகளுக்கும் பயன்படுத்து',
        'Select Categories': 'வகைகளைத் தேர்ந்தெடுக்கவும்',
        'Select Products': 'தயாரிப்புகளைத் தேர்ந்தெடுக்கவும்',
        'Save Offer': 'சலுகையைச் சேமி',
        'Back to POS': 'POS-க்குத் திரும்பு',
        'Share on WhatsApp': 'WhatsApp-இல் பகிர்',
        'Download Image': 'படமாகப் பதிவிறக்கு',
        'Invoice Number': 'விலைப்பட்டியல் எண்',
        'Date & Time': 'தேதி & நேரம்',
        'Applied': 'பயன்படுத்தப்பட்டது',
        'Billed To (Buyer)': 'வாங்குபவர் விவரம்',
        'Payment Status:': 'கட்டண நிலை:',
        'Payment Method:': 'கட்டண முறை:',
        'Unit Price': 'அலகு விலை',
        'GST Rate': 'GST விகிதம்',
        'Tax Breakdown (GST)': 'வரி விவரம் (GST)',
        'Total Tax (CGST + SGST):': 'மொத்த வரி (CGST + SGST):',
        'Computer Generated Invoice - No Physical Signature Required': 'கணினி மூலம் உருவாக்கப்பட்ட விலைப்பட்டியல் - கையொப்பம் தேவையில்லை',
        'Thank you for your business!': 'உங்கள் வணிகத்திற்கு நன்றி!',
        'A copy of': 'இதன் நகல்:',
        'will be dispatched instantly.': 'உடனடியாக அனுப்பப்படும்.',
        'Recipient Email': 'பெறுநர் மின்னஞ்சல்',
        'Send Invoice': 'விலைப்பட்டியலை அனுப்பு',
        'Ready to Share?': 'பகிரத் தயாரா?',
        'Click "Share Now" to send your invoice directly as an image on WhatsApp.': 'உங்கள் விலைப்பட்டியலை WhatsApp-இல் படமாக நேரடியாக அனுப்ப "இப்போது பகிர்" என்பதைக் கிளிக் செய்யவும்.',
        'Share Now': 'இப்போது பகிர்',
        'Cart': 'கூடை',
        'No products found. Add products in inventory.': 'பொருட்கள் எதுவும் இல்லை. இருப்பில் பொருட்களைச் சேர்க்கவும்.',
        'Back to Staff List': 'பணியாளர்கள் பட்டியலுக்குத் திரும்பு',
        'Create Cashier Account': 'காசாளர் கணக்கை உருவாக்கு',
        'Edit Cashier Account': 'காசாளர் கணக்கைத் திருத்து',
        'For:': 'உரியது:',
        'Access Username': 'அணுகல் பயனர் பெயர்',
        'Username must be unique across the system.': 'பயனர் பெயர் கணினியில் தனித்துவமானதாக இருக்க வேண்டும்.',
        'Secure Temporary Password': 'பாதுகாப்பான தற்காலிக கடவுச்சொல்',
        'Give your staff a secure password to access their terminal dashboard.': 'பணியாளர்கள் தங்கள் டாஷ்போர்டை அணுக பாதுகாப்பான கடவுச்சொல்லை வழங்கவும்.',
        'Create Staff Account': 'பணியாளர் கணக்கை உருவாக்கு',
        'Subscription Expiring Soon!': 'சந்தா விரைவில் காலாவதியாகிறது!',
        'Your active plan': 'உங்கள் தற்போதைய திட்டம்',
        'will expire in': 'காலாவதியாகும் காலம்:',
        'Please renew your subscription to avoid service interruption.': 'சேவை தடையைத் தவிர்க்க உங்கள் சந்தாவைப் புதுப்பிக்கவும்.',
        'Renew Now': 'இப்போது புதுப்பி',
        'Global toggle status': 'உலகளாவிய நிலை',
        'OFF': 'தள்ளுபடி',
        'Account:': 'கணக்கு:',
        'Update Password (Optional)': 'கடவுச்சொல்லைப் புதுப்பி (விருப்பத்திற்குரியது)',
        'Leave blank to keep the current password.': 'தற்போதைய கடவுச்சொல்லைத் தக்கவைக்க காலியாக விடவும்.',
        'Create cashier logins to access the POS terminal. Cashier accounts are restricted to sales and billing only.': 'POS முனையத்தை அணுக காசாளர் உள்நுழைவுகளை உருவாக்கவும். காசாளர் கணக்குகள் விற்பனை மற்றும் பில்லிங்கிற்கு மட்டுமே கட்டுப்படுத்தப்பட்டுள்ளன.',
        'Add Cashier': 'காசாளரைச் சேர்',
        'Role': 'பங்கு',
        'Joined': 'இணைந்த தேதி',
        'No Cashiers Yet': 'காசாளர்கள் இன்னும் இல்லை',
        'Create your first Cashier account so your employees can log in and handle billing.': 'உங்கள் பணியாளர்கள் உள்நுழைந்து பில்லிங் செய்ய முதல் காசாளர் கணக்கை உருவாக்கவும்.',
        'Create First Account': 'முதல் கணக்கை உருவாக்கு',
        'Provide details about features included in this tier...': 'இந்த அடுக்கில் உள்ள அம்சங்களைப் பற்றிய விவரங்களை வழங்கவும்...',
        'Search by ID, customer, vendor, bill #...': 'ID, வாடிக்கையாளர், விற்பனையாளர், பில் # மூலம் தேடு...',
        'From:': 'முதல்:',
        'To:': 'வரை:',
        'All Payment Modes': 'அனைத்து கட்டண முறைகள்',
        'Store Credit (Ledger)': 'கடை கடன் (கணக்குப்பேடு)',
        'Store Credit': 'கடை கடன்',
        'Reset': 'மீட்டமை',
        'No invoices match your filters.': 'உங்கள் வடிப்பான்களுடன் பொருந்தும் விலைப்பட்டியல்கள் இல்லை.',
        'No outbound invoices detected.': 'வெளிச்செல்லும் விலைப்பட்டியல்கள் எதுவும் இல்லை.',
        'No procurement records match your filters.': 'வடிப்பான்களுடன் பொருந்தும் கொள்முதல் பதிவுகள் இல்லை.',
        'No procurement records found. Create one to increment stock.': 'கொள்முதல் பதிவுகள் எதுவும் இல்லை. இருப்பை அதிகரிக்க ஒன்றை உருவாக்கவும்.',
        'No transactional GST entries logged yet.': 'பரிவர்த்தனை GST பதிவுகள் இன்னும் இல்லை.',
        '-- Unregistered --': '-- பதிவு செய்யப்படாதது --',
        'No GST records match your filters.': 'வடிப்பான்களுடன் பொருந்தும் GST பதிவுகள் இல்லை.',
        'No recent outbound invoices discovered.': 'சமீபத்திய வெளிச்செல்லும் விலைப்பட்டியல்கள் எதுவும் இல்லை.',
        '-- Select Supplier --': '-- சப்ளையரைத் தேர்ந்தெடுக்கவும் --',
        'Cash Payment': 'ரொக்கக் கட்டணம்',
        'UPI / Digital Transfer': 'UPI / டிஜிட்டல் பரிமாற்றம்',
        '-- Select Stocked Item --': '-- இருப்பில் உள்ள பொருளைத் தேர்ந்தெடுக்கவும் --',
        'Complete Subscription Order': 'சந்தா ஆர்டரை முடிக்கவும்',
        'Secure UPI Payment with Dynamic QR Code': 'மாறும் QR குறியீட்டுடன் பாதுகாப்பான UPI கட்டணம்',
        'Plan Selected': 'தேர்ந்தெடுத்த திட்டம்',
        'Total Payable': 'செலுத்த வேண்டிய மொத்தத் தொகை',
        'Rs.': 'ரூ.',
        'Scan QR to Pay via any UPI App': 'எந்த UPI செயலி மூலமாகவும் செலுத்த QR ஐ ஸ்கேன் செய்யவும்',
        'Receiver UPI ID': 'பெறுநர் UPI ID',
        'Enter 12-Digit UPI Transaction ID / UTR': '12-இலக்க UPI பரிவர்த்தனை ID / UTR ஐ உள்ளிடவும்',
        'Make the payment in your UPI app, then copy and paste the 12-digit transaction/UTR reference ID here.': 'உங்கள் UPI செயலியில் பணம் செலுத்தி, 12-இலக்க பரிவர்த்தனை/UTR எண்ணை இங்கே ஒட்டவும்.',
        'Submit Payment for Verification': 'சரிபார்ப்பிற்குக் கட்டணத்தைச் சமர்ப்பிக்கவும்',
        'Go Back & Cancel': 'பின் சென்று ரத்து செய்',
        'Subscription Expired': 'சந்தா காலாவதியானது',
        'The subscription for': 'இதற்கான சந்தா:',
        'has expired or has been deactivated by the system administrator.': 'காலாவதியாகிவிட்டது அல்லது கணினி நிர்வாகியால் செயலிழக்கச் செய்யப்பட்டுள்ளது.',
        'As the administrator/owner of this shop, you can renew your subscription immediately using Razorpay, or change your active plan tier.': 'இந்தக் கடையின் நிர்வாகி/உரிமையாளராக, நீங்கள் Razorpay மூலம் உடனடியாக சந்தாவைப் புதுப்பிக்கலாம் அல்லது திட்டத்தை மாற்றலாம்.',
        'Renew or Upgrade Subscription': 'சந்தாவைப் புதுப்பிக்கவும் அல்லது மேம்படுத்தவும்',
        'Staff Notification': 'பணியாளர் அறிவிப்பு',
        'Please contact your shop manager or business administrator to renew the subscription so you can resume sales.': 'விற்பனையைத் தொடர சந்தாவைப் புதுப்பிக்குமாறு உங்கள் கடை மேலாளர் அல்லது நிர்வாகியைத் தொடர்பு கொள்ளவும்.',
        'Log Out': 'வெளியேறு',
        'Your Subscription Status': 'உங்கள் சந்தா நிலை',
        'Shop Name:': 'கடையின் பெயர்:',
        'Expired / Suspended': 'காலாவதியானது / இடைநிறுத்தப்பட்டது',
        'Upgrade or renew your plan using Razorpay. Select your preferred billing cycle below:': 'Razorpay மூலம் உங்கள் திட்டத்தை மேம்படுத்தவும் அல்லது புதுப்பிக்கவும். கீழே பில்லிங் காலத்தைத் தேர்ந்தெடுக்கவும்:',
        'No billing data recorded.': 'பில்லிங் தரவு எதுவும் பதிவு செய்யப்படவில்லை.',
        'Fiscal Year': 'நிதி ஆண்டு',
        'successfully purchased plan': 'திட்டத்தை வெற்றிகரமாக வாங்கியது:',
        'Ref:': 'குறிப்பு:',
        'Username:': 'பயனர் பெயர்:',
        'Email / Username': 'மின்னஞ்சல் / பயனர் பெயர்',
        'Username': 'பயனர் பெயர்',
        'Password': 'கடவுச்சொல்',
        'Phone:': 'தொலைபேசி:',
        'No multi-stream financial data discovery logged yet.': 'பல-நிலை நிதித் தரவு இன்னும் பதிவு செய்யப்படவில்லை.',
        'Expired': 'காலாவதியானது',
        'Intelligence Modules Disabled': 'நுண்ணறிவு தொகுதிகள் முடக்கப்பட்டுள்ளன',
        'Smart Insights and Forecasting are currently turned off. Go to Settings to enable them.': 'ஸ்மார்ட் நுண்ணறிவு மற்றும் கணிப்பு தற்போது அணைக்கப்பட்டுள்ளன. இயக்க அமைப்புகளுக்குச் செல்லவும்.',
        'Standard / Premium Only': 'நிலையான / பிரீமியம் மட்டும்',
        'Premium Only': 'பிரீமியம் மட்டும்',
        'Enables tracking of product batches, expiry dates, and intelligent older-batch-first checkout handling.': 'தயாரிப்பு தொகுதிகள், காலாவதி தேதிகள் மற்றும் பழைய தொகுதி முதலில் விற்பனை முறையை இயக்குகிறது.',
        'Premium Feature Locked': 'பிரீமியம் அம்சம் பூட்டப்பட்டுள்ளது',
        'Low Stock Markup': 'குறைந்த இருப்பு விலை உயர்வு',
        'High Demand Markup': 'அதிக தேவை விலை உயர்வு',
        'Clearance Discount': 'இருப்பு விற்பனை தள்ளுபடி',
        'Item Name': 'பொருளின் பெயர்',
        'Add Product / Service': 'தயாரிப்பு / சேவையைச் சேர்',
        'HSN/SAC Code': 'HSN/SAC குறியீடு',
        'Product Image (Optional Override)': 'தயாரிப்பு படம் (விருப்பத்திற்குரியது)',
        'Reset your password securely via 6-digit code or preconfigured security question.': '6-இலக்க குறியீடு அல்லது முன்கூட்டியே அமைத்த பாதுகாப்புக் கேள்வி மூலம் கடவுச்சொல்லைப் பாதுகாப்பாக மீட்டமைக்கவும்.',
        'Operator / Account Username': 'ஆபரேட்டர் / கணக்குப் பயனர் பெயர்',
        'Enter your username': 'உங்கள் பயனர் பெயரை உள்ளிடவும்',
        'Min 6 characters': 'குறைந்தது 6 எழுத்துக்கள்',
        'Re-enter password': 'கடவுச்சொல்லை மீண்டும் உள்ளிடவும்',
        'Enter your preconfigured answer': 'நீங்கள் அமைத்த பதிலை உள்ளிடவும்',
        'Find Account': 'கணக்கைக் கண்டறி',
        'Account Verified': 'கணக்கு சரிபார்க்கப்பட்டது',
        'Option 1': 'விருப்பம் 1',
        'Option 2': 'விருப்பம் 2',
        'Six-Digit Code': 'ஆறு இலக்கக் குறியீடு',
        'Verification Code Issued:': 'வழங்கப்பட்ட சரிபார்ப்புக் குறியீடு:',
        'Choose different account': 'வேறு கணக்கைத் தேர்ந்தெடு',
        'Password Reset Successful!': 'கடவுச்சொல் வெற்றிகரமாக மீட்டமைக்கப்பட்டது!',
        'Your account password has been dynamically updated. You can now log into your console terminal with your new password.': 'உங்கள் கணக்குக் கடவுச்சொல் வெற்றிகரமாகப் புதுப்பிக்கப்பட்டது. இப்போது புதிய கடவுச்சொல்லுடன் உள்நுழையலாம்.',
        'Proceed to Sign In': 'உள்நுழைவுக்குச் செல்லவும்',
        'Return to Sign In': 'உள்நுழைவுக்குத் திரும்பு',
        'Landing Page': 'முகப்புப் பக்கம்',
        'Recovery Setup': 'மீட்பு அமைப்பு',
        'Preconfigured 6-Digit Recovery Code': 'முன்கூட்டியே அமைத்த 6-இலக்க மீட்புக் குறியீடு',
        'Enter 6-digit PIN (e.g. 482915)': '6-இலக்க குறியீட்டை உள்ளிடவும் (எ.கா. 482915)',
        'Enter any 6 digits you remember. Used if you choose 6-Digit Code password recovery.': 'நீங்கள் நினைவில் வைத்திருக்கும் 6 இலக்கங்களை உள்ளிடவும். 6-இலக்க குறியீடு கடவுச்சொல் மீட்பில் இது பயன்படும்.',
        'Both 6-Digit Code and Security Question are actively configured!': '6-இலக்க குறியீடு மற்றும் பாதுகாப்புக் கேள்வி இரண்டும் செயலில் உள்ளமைக்கப்பட்டுள்ளன!',
        'Configure both your 6-digit code and security question to enable instant self-service password recovery!': 'உடனடி சுய-சேவை கடவுச்சொல் மீட்பை இயக்க 6-இலக்க குறியீடு மற்றும் பாதுகாப்புக் கேள்வி இரண்டையும் உள்ளமைக்கவும்!',
        'Enter Preconfigured 6-Digit Code': 'முன்கூட்டியே அமைத்த 6-இலக்க குறியீட்டை உள்ளிடவும்',
        'Enter your 6-digit PIN': 'உங்கள் 6-இலக்க குறியீட்டை உள்ளிடவும்',
        'This account has not preconfigured a 6-digit recovery code yet. Set it up from your dashboard sidebar': 'இந்தக் கணக்கிற்கு 6-இலக்க மீட்புக் குறியீடு இன்னும் அமைக்கப்படவில்லை. டாஷ்போர்டு பக்கவாட்டுப் பட்டியில் உள்ள',
        'menu, or try Option 2.': 'மெனு மூலம் அமைக்கவும் அல்லது விருப்பம் 2-ஐ முயற்சிக்கவும்.',
        'This account has not preconfigured a 6-digit recovery code yet. Set it up from your dashboard sidebar Recovery Setup menu, or try Option 2.': 'இந்தக் கணக்கிற்கு 6-இலக்க மீட்புக் குறியீடு இன்னும் அமைக்கப்படவில்லை. டாஷ்போர்டு பக்கவாட்டுப் பட்டியில் உள்ள மீட்பு அமைப்பு மூலம் அமைக்கவும் அல்லது விருப்பம் 2-ஐ முயற்சிக்கவும்.',
        'days': 'நாட்கள்',
        'day': 'நாள்',
        'months': 'மாதங்கள்',
        'for': 'க்கு',
        'in': 'இல்',
        'of': 'இன்',
        'and': 'மற்றும்',
        'Upload Paid Screenshot': 'பணம் செலுத்திய ஸ்கிரீன்ஷாட்டைப் பதிவேற்றவும்',
        'Screenshot attached': 'ஸ்கிரீன்ஷாட் இணைக்கப்பட்டது',
        'View Screenshot': 'ஸ்கிரீன்ஷாட்டைப் பார்',
        'Payment Screenshot': 'கட்டண ஸ்கிரீன்ஷாட்',
        'Name in Tamil': 'தமிழ் பெயர்',
        'Tax Invoice (IGST)': 'வரி விலைப்பட்டியல் (IGST)',
        'Tax Invoice': 'வரி விலைப்பட்டியல்',
        'Invoice Number': 'விலைப்பட்டியல் எண்',
        'Quotation Number': 'விலை மதிப்பீட்டு எண்',
        'Quotation': 'விலை மதிப்பீடு',
        'Quotations': 'விலை மதிப்பீடுகள்',
        'Company Quotations': 'நிறுவன விலை மதிப்பீடுகள்',
        'Create Quotation (No Stock Deduction)': 'விலை மதிப்பீடு உருவாக்கு (இருப்பு குறையாது)',
        'Convert to Invoice': 'விலைப்பட்டியலாக மாற்று',
        'Print Quotation': 'விலை மதிப்பீட்டை அச்சிடு',
        'All Quotations': 'அனைத்து விலை மதிப்பீடுகள்',
        'Date & Time': 'தேதி மற்றும் நேரம்',
        'Date Issued': 'வழங்கப்பட்ட தேதி',
        'Valid Until': 'செல்லுபடியாகும் தேதி',
        'Billed To (Buyer)': 'வாங்குபவர் விவரம்',
        'Prepared For (Customer)': 'வாடிக்கையாளர் விவரம்',
        'Payment Summary': 'கட்டண சுருக்கம்',
        'Quotation Summary': 'மதிப்பீட்டு சுருக்கம்',
        'Payment Status': 'கட்டண நிலை',
        'Payment Method': 'கட்டண முறை',
        'Quotation Status': 'மதிப்பீட்டு நிலை',
        'Pricing Mode': 'விலை முறை',
        'GST Estimate': 'GST மதிப்பீடு',
        'Non-GST Estimate': 'GST இல்லாத மதிப்பீடு',
        'Currency': 'நாணயம்',
        'Item / Description': 'பொருள் / விவரம்',
        'HSN/SAC': 'HSN/SAC',
        'Qty': 'அளவு',
        'Unit Price': 'அலகு விலை',
        'GST Rate': 'GST விகிதம்',
        'IGST Rate': 'IGST விகிதம்',
        'Tax Breakdown (GST)': 'வரி விவரம் (GST)',
        'Tax Breakdown (IGST)': 'வரி விவரம் (IGST)',
        'Estimated Tax Breakdown (GST)': 'மதிப்பிடப்பட்ட வரி விவரம் (GST)',
        'IGST (Inter-state @ 100%)': 'IGST (மாநிலங்களுக்கு இடையே @ 100%)',
        'IGST (Inter-state)': 'IGST (மாநிலங்களுக்கு இடையே)',
        'Total GST Collected': 'மொத்த GST வசூல்',
        'Total IGST Collected': 'மொத்த IGST வசூல்',
        'Total Estimated GST': 'மொத்த மதிப்பிடப்பட்ட GST',
        'Subtotal (Tax Excl.)': 'துணை மொத்தம் (வரி தவிர)',
        'Total Tax (CGST + SGST)': 'மொத்த வரி (CGST + SGST)',
        'Total Tax (IGST)': 'மொத்த வரி (IGST)',
        'Estimated Tax (CGST + SGST)': 'மதிப்பிடப்பட்ட வரி (CGST + SGST)',
        'Festival Discount': 'பண்டிகை தள்ளுபடி',
        'Grand Total': 'மொத்த தொகை',
        'Estimated Total': 'மதிப்பிடப்பட்ட மொத்தம்',
        'Computer Generated Invoice': 'கணினி உருவாக்கிய விலைப்பட்டியல்',
        'No Physical Signature Required': 'கையொப்பம் தேவையில்லை',
        'Thank you for your business!': 'உங்கள் வணிகத்திற்கு நன்றி!',
        'Thank you for your inquiry!': 'உங்கள் விசாரணைக்கு நன்றி!',
        'This is a Quotation / Price Estimate': 'இது ஒரு விலை மதிப்பீடு மட்டுமே',
        'Not a Tax Invoice': 'வரி விலைப்பட்டியல் அல்ல',
        'Valid subject to stock availability': 'இருப்புக்கு ஏற்ப செல்லுபடியாகும்',
        'IGST (Optional Inter-state)': 'IGST (விருப்பம் - வெளி மாநிலம்)',
        'Quotes': 'மதிப்பீடுகள்',
        'Invoice': 'விலைப்பட்டியல்'
    }
};

let currentLang = localStorage.getItem('posLang') || 'EN';
const _transRegexCache = new Map();

function escapeRegExp(str) {
    return str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function getEnRegex(key) {
    if (_transRegexCache.has(key)) return _transRegexCache.get(key);
    const leftBoundary = /^[A-Za-z0-9]/.test(key) ? '(?<![A-Za-z0-9])' : '';
    const rightBoundary = /[A-Za-z0-9]$/.test(key) ? '(?![A-Za-z0-9])' : '';
    const re = new RegExp(leftBoundary + escapeRegExp(key) + rightBoundary, 'g');
    _transRegexCache.set(key, re);
    return re;
}

function applyTranslationToString(rawStr, keys, taDict, toTamil) {
    if (!rawStr) return rawStr;
    let result = rawStr.trim().replace(/\s+/g, ' ');
    if (!result) return rawStr;

    if (toTamil) {
        for (let key of keys) {
            if (!key || key.trim() === '' || !taDict[key]) continue;
            if (result.includes(key)) {
                result = result.replace(getEnRegex(key), taDict[key]);
            }
        }
        // Dynamic alert matching for Operations Feed
        if (result.includes('expired on')) {
            const match = result.match(/Batch\s+'([^']+)'\s+of\s+'([^']+)'\s+expired\s+on\s+([^!]+)!/);
            if (match) {
                result = `தொகுதி '${match[1]}' (தயாரிப்பு: '${match[2]}') ${match[3]} அன்று காலாவதியானது!`;
            }
        }
        if (result.includes('expires in')) {
            const match = result.match(/Batch\s+'([^']+)'\s+of\s+'([^']+)'\s+expires\s+in\s+(\d+)\s+days\s+\(([^)]+)\)\./);
            if (match) {
                result = `தொகுதி '${match[1]}' (தயாரிப்பு: '${match[2]}') ${match[3]} நாட்களில் (${match[4]}) காலாவதியாகிறது.`;
            }
        }
        if (result.includes('will run out in approximately')) {
            const match = result.match(/Product\s+'([^']+)'\s+will\s+run\s+out\s+in\s+approximately\s+(\d+)\s+days\s+based\s+on\s+sales\s+velocity\./);
            if (match) {
                result = `தயாரிப்பு '${match[1]}' விற்பனை வேகத்தின் அடிப்படையில் சுமார் ${match[2]} நாட்களில் தீர்ந்துவிடும்.`;
            }
        }
        if (result.includes('is below low stock threshold')) {
            const match = result.match(/Product\s+'([^']+)'\s+is\s+below\s+low\s+stock\s+threshold\.\s+Current\s+stock:\s+(\d+)\./);
            if (match) {
                result = `தயாரிப்பு '${match[1]}' குறைந்த இருப்பு வரம்பிற்குக் கீழே உள்ளது. தற்போதைய இருப்பு: ${match[2]}.`;
            }
        }
    } else {
        for (let key of keys) {
            const taVal = taDict[key];
            if (!taVal || taVal.trim() === '') continue;
            if (result.includes(taVal)) {
                result = result.split(taVal).join(key);
            }
        }
    }

    return result;
}

function translateDOM() {
    const enDict = translations['EN'] || {};
    const taDict = translations['TA'] || {};

    // Collect all unique keys from both EN and TA
    let allKeys = Array.from(new Set([...Object.keys(enDict), ...Object.keys(taDict)]));

    // Sort keys based on length descending to translate longer multi-word phrases first
    let keys = [...allKeys];
    if (currentLang === 'TA') {
        keys.sort((a, b) => b.length - a.length);
    } else {
        keys.sort((a, b) => {
            const lenB = (taDict[b] || '').length;
            const lenA = (taDict[a] || '').length;
            return lenB - lenA;
        });
    }

    const toTamil = currentLang === 'TA';

    // Translate document title
    if (document.title) {
        const nextTitle = applyTranslationToString(document.title, keys, taDict, toTamil);
        if (nextTitle !== document.title.trim().replace(/\s+/g, ' ')) {
            document.title = nextTitle;
        }
    }

    // Traverse and replace text nodes using tree walker
    const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null, false);
    let n;
    while (n = walk.nextNode()) {
        if (n.parentElement && (
            n.parentElement.closest('[data-doc-lang]') ||
            n.parentElement.tagName === 'SCRIPT' ||
            n.parentElement.tagName === 'STYLE' ||
            n.parentElement.tagName === 'NOSCRIPT' ||
            n.parentElement.tagName === 'TEXTAREA' ||
            n.parentElement.tagName === 'CODE' ||
            n.parentElement.tagName === 'PRE'
        )) {
            continue;
        }

        const rawText = n.textContent;
        const trimmed = rawText.trim();
        if (!trimmed) continue;

        const leadingSpace = rawText.match(/^\s*/)[0];
        const trailingSpace = rawText.match(/\s*$/)[0];
        const normalized = trimmed.replace(/\s+/g, ' ');
        const translated = applyTranslationToString(normalized, keys, taDict, toTamil);

        if (translated !== normalized) {
            n.textContent = leadingSpace + translated + trailingSpace;
        }
    }

    // Translate input & textarea placeholders
    document.querySelectorAll('input[placeholder], textarea[placeholder]').forEach(el => {
        const ph = el.getAttribute('placeholder');
        if (!ph) return;
        const normalizedPh = ph.trim().replace(/\s+/g, ' ');
        const translatedPh = applyTranslationToString(normalizedPh, keys, taDict, toTamil);
        if (translatedPh !== normalizedPh) {
            el.setAttribute('placeholder', translatedPh);
        }
    });

    // Swap product/service names using optional Tamil names (data-en-name / data-ta-name)
    document.querySelectorAll('[data-en-name]').forEach(el => {
        if (el.closest('[data-doc-lang]')) return;
        const enName = el.getAttribute('data-en-name');
        const taName = el.getAttribute('data-ta-name');
        if (toTamil && taName && taName.trim() !== '') {
            el.textContent = taName;
        } else if (enName) {
            el.textContent = enName;
        }
    });

    const langText = document.getElementById('langText');
    if (langText) {
        langText.innerText = currentLang;
    }
}

function toggleLanguage() {
    currentLang = currentLang === 'EN' ? 'TA' : 'EN';
    localStorage.setItem('posLang', currentLang);
    translateDOM();
    
    if (currentLang === 'TA') {
        showToast('தமிழ் மொழி தேர்ந்தெடுக்கப்பட்டது', 'success');
    } else {
        showToast('English selected', 'success');
    }
}

// Trigger initial translation if stored preference is TA, avoiding race conditions
function initLanguage() {
    if (currentLang === 'TA') {
        setTimeout(translateDOM, 100); // Let dynamic content load a bit first
    }
}

if (document.readyState === 'interactive' || document.readyState === 'complete') {
    initLanguage();
    initLogoContrast();
} else {
    document.addEventListener('DOMContentLoaded', () => {
        initLanguage();
        initLogoContrast();
    });
}

// Auto-detect white/light transparent business logos so they remain visible on white cards
function adaptLogoContrast(img) {
    if (!img || !img.complete || img.naturalWidth === 0) return;
    try {
        const canvas = document.createElement('canvas');
        const size = 48;
        canvas.width = size;
        canvas.height = size;
        const ctx = canvas.getContext('2d', { willReadFrequently: true });
        ctx.drawImage(img, 0, 0, size, size);
        const data = ctx.getImageData(0, 0, size, size).data;

        let visibleCount = 0;
        let lumSum = 0;
        for (let i = 0; i < data.length; i += 4) {
            if (data[i + 3] > 25) {
                visibleCount++;
                lumSum += 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
            }
        }
        if (visibleCount === 0) return;
        const avgLum = lumSum / visibleCount;

        const container = img.closest('.biz-logo-box, .logo-container-card');
        if (avgLum > 220) {
            if (img.getAttribute('data-logo-mode') === 'print') {
                img.style.setProperty('filter', 'brightness(0)', 'important');
            } else if (container) {
                container.classList.remove('bg-white');
                container.classList.add('white-logo-dark-bg');
                container.style.setProperty('background', '#0f172a', 'important');
                container.style.setProperty('background-color', '#0f172a', 'important');
                container.style.setProperty('border-color', '#334155', 'important');
            }
        }
    } catch (e) {
        // Ignore cross-origin canvas errors
    }
}

function initLogoContrast() {
    document.querySelectorAll('img.biz-logo-img').forEach(img => {
        if (img.complete && img.naturalWidth > 0) {
            adaptLogoContrast(img);
        } else {
            img.addEventListener('load', () => adaptLogoContrast(img), { once: true });
        }
    });
}
window.addEventListener('load', initLogoContrast);

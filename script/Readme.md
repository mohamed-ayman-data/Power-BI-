# 📁 Scripts Folder Documentation

This folder contains all supplementary files used to support the **Electric Vehicle in 2025 – Power BI Dashboard** project.  
These scripts are not executed inside Power BI but serve as documentation and automation references that demonstrate the full analytical workflow.

---

## 📌 Folder Contents

### 3️⃣ `ev_image_scraper.py`
A Python script  used to:
- Search vehicle images online  
- Extract and validate direct image URLs  
- Export them into `vehicle_images.csv`  
- Automate enrichment of the Power BI report  

This script highlights:
-  Python fundamentals  
- The ability to integrate multiple tools (Python → Power BI)  
- Workflow automation  
- Practical real-world problem solving  

## ⚠️ Important Note — Running the Python Script

To run the `ev_image_scraper.py` script correctly, you **must** provide a text file named **`vehicle.txt`** or **`vehicle.csv`** in the same directory as the script.

### Required:
- The file **must** be named exactly: `vehicle.txt`
- It should contain the list of EV *brand–model* pairs, one per line  
  Example:
  - Tesla Model 3
  - BMW i4


---

### 1️⃣ `DAX_Measures.txt`
A full collection of all DAX measures used to build KPIs, visuals, and performance comparisons in the Power BI report.  
Each measure is written with:
- Clear structure  
- Proper naming conventions  
- Professional comments  
- Logical grouping (Efficiency, Battery, Charging, Range, Images, etc.)

This file demonstrates your skills in:
- DAX modeling  
- KPI construction  
- Calculation design  
- Dashboard logic  

---


## 📌 Purpose of the `/scripts` Folder

The goal of this folder is to **demonstrate your end-to-end data analyst workflow**, including:

✔ Data Cleaning  
✔ Data Modeling  
✔ KPI Development  
✔ Automation  
✔ Documentation Practices  
✔ Multi-tool Integration (Power BI + Python)

---

## 📌 Notes for Reviewers
The main `.pbix` file in the repository uses these scripts as references.  
No script needs to be executed to view the dashboard — they exist for transparency and educational value.

---

## 📬 Contact
For additional questions or project discussion:  
**Mohamed Ayman** – Data Analyst  


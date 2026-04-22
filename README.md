# wheely-easy
This project develops a data-driven approach to understanding wheelchair accessibility in urban environments.![image-20260422150700689](C:\Users\sipoX\AppData\Roaming\Typora\typora-user-images\image-20260422150700689.png)

Cities often appear easy to navigate, but for wheelchair users, everyday journeys are shaped by barriers that are not captured in conventional datasets. This project uses high-resolution mobile LiDAR data to identify these hidden constraints and construct a *wheelability network* that reflects real-world accessibility.

---

## 🚀 Project overview

Using dense 3D point cloud data collected in Bradford, we:

- Detect **dropped kerbs** to identify where crossings are possible  
- Extract and assess **sidewalks** based on slope and width  
- Combine these elements into a **wheelability network** that captures both accessibility and connectivity  

This allows accessibility to be analysed not just as isolated features, but as a connected system.

---

## 📊 Data

The project uses high-resolution **mobile LiDAR data** collected by Visualizing heritage team in University of Bradford, which captured at millions of points per second using a vehicle-mounted scanning system.

---

## 🧠 Method

The workflow is designed around real-world mobility constraints:

1. **Dropped kerb detection**  
   Identify accessible crossing points based on kerb geometry  

2. **Sidewalk reconstruction**  
   Extract sidewalks using a curb-driven approach  

3. **Accessibility scoring**  
   Evaluate slope and width to quantify usability  

4. **Network construction**  
   Integrate sidewalks and crossings into a wheelability network  

---

## 📑 Presentation

The project was presented at **GISRUK 2026**.

📂 Abstract available here: [Wheely Easy: Creating a Wheelability Network for Bradford](https://zenodo.org/records/19390694)

---

## 🏆 Recognition

This work received the **GISRUK & OSGeo:UK GoFundGeo Award**, which supports projects with strong potential for open-source geospatial impact.

---

## 🔧 Code

🚧 Code will be released soon.

We are currently preparing a clean and reusable implementation of the full workflow, with the aim of making it accessible to the wider geospatial community.

---

## 🤝 Acknowledgements

This research is funded by the **Healthy Urban Places (HUP)** consortium through the **Data Scientist Development Programme (DSDP)** at the **Leeds Institute of Data Analytics (LIDA)**. The study uses high-resolution mobile mapping data provided by the **Visualising Heritage** team at the University of Bradford.



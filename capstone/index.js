/* Audrey Fellows, William Ervin
 * index.js
 * version 1.0.0
 * Last modified: 11.30.2026
 * */

 //hamburger menu open and close
 function openMenu()
 {
      document.getElementById("hamburger")
		 .style.transform = "translateX(0)";
      document.getElementById("overlay").style.display = "block";
 }
 function closeMenu()
 {
      document.getElementById("hamburger")
                 .style.transform = "translateX(-100%)";
      document.getElementById("overlay").style.display = "none";
 }

// function to show hidden submenu
function toggleStatsMenu()                                                  {                                                                                   document.getElementById("stats_submenu")                                    .classList.toggle("open");                                          }
const API = "api.php";
let weekChart, yearChart;

// Date -> YYYY-MM-DD in local time
function fmt(d) 
{  
  const p = n => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

function mondayOf(d) 
{
  const x = new Date(d.getFullYear(), d.getMonth(), d.getDate());             x.setDate(x.getDate() - ((x.getDay() + 6) % 7));
  return x;
}

function drawBar(existing, canvasId, labels, counts) 
{                        
  if (existing) existing.destroy();
  return new Chart(document.getElementById(canvasId), 
  { type: "bar", 
    data: { labels, 
    datasets: [{ label: "Videos", data: counts,
    backgroundColor: "#4c78a8" }] },
    options: { responsive: true, maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: { y: { beginAtZero: true, ticks: { precision: 0 } } }
    }
  });
}

// Loader function
async function loadWeek() 
{
  const start = document.getElementById("weekStart").value;
  const r = await fetch(`${API}?action=week&start=${start}`).then(r => r.json());
  weekChart = drawBar(weekChart, "weekChart", r.labels, r.counts);
}

function shiftWeek(days) 
{
  const el = document.getElementById("weekStart");
  const d = new Date(el.value + "T00:00:00");
  d.setDate(d.getDate() + days);
  el.value = fmt(d);
  loadWeek();
}

document.getElementById("weekStart").value = fmt(mondayOf(new Date()));
document.getElementById("weekStart").onchange = loadWeek;
document.getElementById("weekPrev").onclick = () => shiftWeek(-7);
document.getElementById("weekNext").onclick = () => shiftWeek(7);

loadWeek();


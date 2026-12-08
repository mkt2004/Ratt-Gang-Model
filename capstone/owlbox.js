// William Ervin
// owlbox.js
// javascript functions used in owlbox.html
// 11.05.2026

	
	// service worker for downloading web app to mobile
        if ('serviceWorker' in navigator)
        {
                navigator.serviceWorker.register('service-worker.js');
        }

	// hamburger menu open and close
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

	// user menu open and close
	function openUser()
	{
		document.getElementById("user_menu")
                        .style.transform = "translateX(0)";
                document.getElementById("overlay").style.display = "block";
	}
	function closeUser()
	{
		document.getElementById("user_menu")
                        .style.transform = "translateX(100%)";
                document.getElementById("overlay").style.display = "none";
	}

	// function to show hidden submenu
	function toggleStatsMenu()
	{
    		document.getElementById("stats_submenu")
        	.classList.toggle("open");
	}

	// functions for modal credentials menu
	function openCredentials()
	{
		document.getElementById("credentialsModal")
            		.style.display = "block";
	}

	function closeCredentials()
	{
    		document.getElementById("credentialsModal")
            		.style.display = "none";
	}
	
	function openRegister()
	{
    		closeCredentials();
		document.getElementById("registerModal")
        	.style.display = "block";
	}

	function closeRegister()
	{
    		document.getElementById("registerModal")
        	.style.display = "none";
		openCredentials();
	}

	function backToLogin()
	{
    		closeRegister();
    		openCredentials();
	}

	// function to log in
	async function login()
	{
		const email =
			document.getElementById("email").value;
		const password =
			document.getElementById("password").value;
		const response = await fetch("api.php?action=login",
		{
			method: "POST",
			headers:
			{
				"Content-Type": "application/json"
			},
			body: JSON.stringify(
			{
				email,
				password
			})
		});
			const result = await response.json();
			if(result.success)
			{
				closeCredentials();
				alert("Login Successful!");
			}
			else
			{
				alert("Invalid username or password");
			}
		}

	async function logout()
	{
		await fetch("api.php?action=logout");
		openCredentials();
	}

	async function registerUser()
	{
    		const first_name =
        	document.getElementById("reg_first_name").value;
		const last_name =
		document.getElementById("reg_last_name").value;
    		const email =
        	document.getElementById("reg_email").value;
		const password =
        	document.getElementById("reg_password").value;
		try
    		{
        		const response =
            		await fetch("api.php?action=register",
                	{
                    		method: "POST",

                    		headers:
                    		{
                        		"Content-Type":
                            		"application/json"
                    		},
                    		body: JSON.stringify(
                    		{
                        		first_name,
                        		last_name,
                        		email,
                        		password
                    		})
                	});

        	const result = await response.json();
		if(result.success)
        	{
            		alert("Registration successful!");
			closeRegister();
            		openCredentials();
			document.getElementById("email").value = email;
			document.getElementById("password").value = "";
        	}
        	else
        	{
            		alert(result.message || "Registration failed");
        	}
    		}
    		catch(error)
    		{
        		console.error(error);
			alert("Unable to register");
    		}
	}

	async function openProfile()
	{
    		try
    		{
        		const response =
            		await fetch("api.php?action=profile");
        		const result = await response.json();
        		if (!result.success)
        		{
            			alert("Please login first.");
            			return;
        		}
			document.getElementById(
                        "profile_title").textContent =
                        result.user.FIRST_NAME + "'s Profile";
			document.getElementById(
            		"profile_first_name").textContent =
            		result.user.FIRST_NAME;
			document.getElementById(
            		"profile_last_name").textContent =
            		result.user.LAST_NAME;
			document.getElementById(
			"profile_email").textContent =
            		result.user.EMAIL;
			document.getElementById(
            		"profile_role").textContent =
            		result.user.ROLE;
			document.getElementById(
            		"profile_created"
        		).textContent =
            		result.user.CREATED_AT;
			document.getElementById(
            		"profileModal").style.display = "block";
    		}
    		catch(error)
    		{
        		console.error(error);
			alert("Unable to load profile.");
    		}
	}
	
	function closeProfile()
	{
		document.getElementById(
			"profileModal").style.display = "none";
	}

        // function to load and format current date and time
        function updateTime()
        {
                const now = new Date();
                const month = now.toLocaleString("en-US",
                        {month: "short" });
                const day = now.getDate();
                let hours = now.getHours();
                const minutes = 
			now.getMinutes().toString().padStart(2, "0");
                const ampm = hours >= 12 ? "pm" : "am";
                hours = hours % 12 || 12;
                const format = `${month} ${day} ${hours}:${minutes}${ampm}`;
                document.getElementById("date_time").textContent = format;
        }
	
	//function to return previous noon
	function getMostRecentNoon()
	{
    		const now = new Date();
		const noon = new Date(
        	now.getFullYear(),
        	now.getMonth(),
        	now.getDate(),
       	 	12, 0, 0, 0
    		);
		// If it's before noon, use yesterday's noon
    		if (now < noon)
    		{
        		noon.setDate(noon.getDate() - 1);
    		}
		return `${noon.getMonth() + 1}/${noon.getDate()}`;
	}
	
        // function to prompt button spin and call other functions
        function spinAndUpdate()
        {
                const btn = document.getElementById("refresh");
                btn.classList.add("spin");
                setTimeout(() => btn.classList.remove("spin"), 600);
                updateTime();
                showLastRefresh();
        }
	
	// function to save each time page is unloaded
        function saveLastRefresh()
        {
                const now = new Date();
                localStorage.setItem("lastRefresh", now.toISOString());
        }
	const API = "api.php";
        async function loadCount()
	{
  		const r = 
		await fetch(`${API}?action=counts`).then(r => r.json());
  		document.getElementById("big_count").textContent = 
			r.since_noon;
	}
	
	// funtiction to open in-app media player
	function openVideo(videoFile)
	{
		const overlay = document.getElementById("vid_overlay");
		const video = document.getElementById("owl_vid");
		video.src = videoFile;
		overlay.style.display = "flex";
		video.load();
		video.play();
	}
	
	// function to close in-app media player 
	function closeVideo()
	{
		const overlay = document.getElementById("vid_overlay");
		const video = document.getElementById("owl_vid");
		video.pause();
		video.currentTime = 0;
		overlay.style.display = "none";
	}
	
	loadCount();

	setInterval(loadCount, 60000);   
	// refresh the two counts every minute
	function updateStartDate()
	{
   	 	document.getElementById("start_date").textContent =
        	getMostRecentNoon();
	}

	window.addEventListener("load", updateStartDate);
        window.addEventListener("load", updateTime);
        window.addEventListener("beforeunload", saveLastRefresh);
	window.addEventListener("DOMContentLoaded", async () =>
	{
    		const response = await fetch("api.php?action=checkLogin");
		const result = await response.json();
		if(!result.loggedIn)
		{
			openCredentials();
		}
	});

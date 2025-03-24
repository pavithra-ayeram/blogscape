document.addEventListener("DOMContentLoaded", function () {
    setupSidebarToggle();
    setupNavigationLinks();
    fetchBlogs();
});

// Function to set up sidebar toggle event
function setupSidebarToggle() {
    const toggleButton = document.querySelector(".toggle-option");
    if (toggleButton) {
        toggleButton.removeEventListener("click", toggleSidebar); // Avoid duplicate listeners
        toggleButton.addEventListener("click", toggleSidebar);
    }
}

// Sidebar toggle function
function toggleSidebar() {
    const sidebar = document.querySelector('.sidebar');
    const mainContent = document.querySelector('.main-content');
    sidebar.classList.toggle('collapsed');
    mainContent.style.marginLeft = sidebar.classList.contains('collapsed') ? '60px' : '250px';
}

// Function to handle navigation links
function setupNavigationLinks() {
    document.querySelectorAll("nav a").forEach(link => {
        link.addEventListener("click", function () {
            window.location.href = this.getAttribute("href"); // Navigate to Flask route
        });
    });
}

// Function to fetch blogs
function fetchBlogs(category = "") {
    let url = category ? `/get_blogs?category=${category}` : "/get_blogs"; // Relative Flask route

    fetch(url)
        .then(response => {
            if (!response.ok) {
                throw new Error("Network response was not ok");
            }
            return response.json();
        })
        .then(blogs => {
            let blogContainer = document.getElementById("blog-container");
            if (blogContainer) {
                blogContainer.innerHTML = ""; // Clear existing blogs

                blogs.forEach(blog => {
                    let blogElement = `
                        <div class="post">
                            <h3>${blog.title}</h3>
                            <p>${blog.content}</p>
                            <span class="category-tag">${blog.category}</span>
                        </div>
                    `;
                    blogContainer.innerHTML += blogElement;
                });
            }
        })
        .catch(error => {
            console.error("Error fetching blogs:", error);
        });
}


function addPost() {
    const category = document.getElementById('category').value;
    const title = document.getElementById('title').value;
    const content = document.getElementById('content').value;
    if (title && content) {
        const post = document.createElement('div');
        post.classList.add('post');
        post.innerHTML = `<h3>Category: ${category}</h3><h2>${title}</h2><p>${content}</p><div class='comment-section'><input type='text' placeholder='Leave a comment...' onkeypress='addComment(event, this)'></div>`;
        document.getElementById('posts').prepend(post);
        document.getElementById('title').value = '';
        document.getElementById('content').value = '';
    }
}

function addComment(event, input) {
    if (event.key === 'Enter' && input.value.trim() !== '') {
        const comment = document.createElement('p');
        comment.classList.add('comment');
        comment.textContent = input.value;
        input.parentNode.appendChild(comment);
        input.value = '';
    }
}

// Scroll progress bar
window.addEventListener('scroll', function() {
    let scrollTop = document.documentElement.scrollTop;
    let scrollHeight = document.documentElement.scrollHeight - document.documentElement.clientHeight;
    let progress = (scrollTop / scrollHeight) * 100;
    document.getElementById('progress-bar').style.width = progress + '%';
});

function toggleSidebar() {
    const sidebar = document.querySelector('.sidebar');
    const mainContent = document.querySelector('.main-content');
    sidebar.classList.toggle('collapsed');
    mainContent.style.marginLeft = sidebar.classList.contains('collapsed') ? '60px' : '250px';
}

document.addEventListener("DOMContentLoaded", function() {
    document.querySelector(".toggle-option").addEventListener("click", toggleSidebar);
});

// Load blogs from Flask route instead of localStorage
document.addEventListener("DOMContentLoaded", function() {
    fetchBlogs();
});

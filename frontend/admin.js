const apiBase = "/api";
const loginSection = document.getElementById("login-section");
const adminPanel = document.getElementById("admin-panel");
const loginForm = document.getElementById("login-form");
const loginResult = document.getElementById("login-result");
const logoutButton = document.getElementById("logout-button");
const clubTable = document.getElementById("club-table");
const applicationTable = document.getElementById("application-table");
const clubForm = document.getElementById("club-form");
const clubResult = document.getElementById("club-result");

let adminToken = null;

function setAuth(token) {
    adminToken = token;
    if (token) {
        localStorage.setItem("adminToken", token);
    } else {
        localStorage.removeItem("adminToken");
    }
}

function getAuthHeader() {
    return adminToken ? { Authorization: `Bearer ${adminToken}` } : {};
}

async function fetchJson(url, options = {}) {
    options.headers = { "Content-Type": "application/json", ...(options.headers || {}) };
    const response = await fetch(url, options);
    return response.json();
}

function renderClubRow(club) {
    return `
        <tr>
            <td>${club.id}</td>
            <td>${club.name}</td>
            <td>${club.category}</td>
            <td>${club.tags.join(", ")}</td>
            <td>${club.recruitment_period}</td>
            <td>${club.quota}</td>
            <td>${club.hotness}</td>
        </tr>
    `;
}

function renderApplicationRow(application) {
    return `
        <tr>
            <td>${application.id}</td>
            <td>${application.name}</td>
            <td>${application.student_id}</td>
            <td>${application.club_name}</td>
            <td>${application.reason}</td>
            <td>${application.status}</td>
            <td>
                <button data-id="${application.id}" data-status="已通过" class="status-button">通过</button>
                <button data-id="${application.id}" data-status="已拒绝" class="status-button">拒绝</button>
            </td>
        </tr>
    `;
}

function showPanel() {
    loginSection.classList.add("hidden");
    adminPanel.classList.remove("hidden");
}

function hidePanel() {
    loginSection.classList.remove("hidden");
    adminPanel.classList.add("hidden");
}

async function loadAdminData() {
    try {
        const clubs = await fetchJson(`${apiBase}/clubs`);
        const applications = await fetchJson(`${apiBase}/applications`, {
            headers: getAuthHeader(),
        });
        clubTable.innerHTML = `
            <table>
                <thead>
                    <tr><th>ID</th><th>名称</th><th>类别</th><th>标签</th><th>招新</th><th>名额</th><th>热度</th></tr>
                </thead>
                <tbody>
                    ${clubs.map(renderClubRow).join("")}
                </tbody>
            </table>
        `;
        applicationTable.innerHTML = `
            <table>
                <thead>
                    <tr><th>ID</th><th>姓名</th><th>学号</th><th>社团</th><th>理由</th><th>状态</th><th>操作</th></tr>
                </thead>
                <tbody>
                    ${applications.map(renderApplicationRow).join("")}
                </tbody>
            </table>
        `;
        document.querySelectorAll(".status-button").forEach((button) => {
            button.addEventListener("click", async (event) => {
                const id = event.target.dataset.id;
                const status = event.target.dataset.status;
                const result = await fetchJson(`${apiBase}/admin/applications/${id}/status`, {
                    method: "POST",
                    headers: getAuthHeader(),
                    body: JSON.stringify({ status }),
                });
                clubResult.textContent = result.message || result.error;
                await loadAdminData();
            });
        });
    } catch (error) {
        clubResult.textContent = "加载管理员数据失败，请检查后端服务。";
    }
}

loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const username = document.getElementById("login-username").value.trim();
    const password = document.getElementById("login-password").value.trim();
    if (!username || !password) {
        loginResult.textContent = "请输入用户名和密码。";
        return;
    }

    const result = await fetchJson(`${apiBase}/login`, {
        method: "POST",
        body: JSON.stringify({ username, password }),
    });
    if (result.token) {
        setAuth(result.token);
        loginResult.textContent = "登录成功。";
        showPanel();
        await loadAdminData();
    } else {
        loginResult.textContent = result.error || "登录失败。";
    }
});

logoutButton.addEventListener("click", () => {
    setAuth(null);
    hidePanel();
});

clubForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const name = document.getElementById("club-name").value.trim();
    const category = document.getElementById("club-category").value.trim();
    const tags = document.getElementById("club-tags").value.split(",").map(t => t.trim()).filter(Boolean);
    const description = document.getElementById("club-description").value.trim();
    const recruitment_period = document.getElementById("club-recruitment").value.trim();
    const quota = Number(document.getElementById("club-quota").value);
    const contact = document.getElementById("club-contact").value.trim();
    const hotness = Number(document.getElementById("club-hotness").value);

    if (!name || !category || tags.length === 0 || !description || !recruitment_period || !quota || !contact) {
        clubResult.textContent = "请完整填写社团信息。";
        return;
    }

    const result = await fetchJson(`${apiBase}/admin/clubs`, {
        method: "POST",
        headers: getAuthHeader(),
        body: JSON.stringify({ name, category, tags, description, recruitment_period, quota, contact, hotness }),
    });
    clubResult.textContent = result.message || result.error;
    if (result.success) {
        clubForm.reset();
        await loadAdminData();
    }
});

(function () {
    const storedToken = localStorage.getItem("adminToken");
    if (storedToken) {
        adminToken = storedToken;
        showPanel();
        loadAdminData();
    }
})();

const apiBase = "http://127.0.0.1:5000/api";
const clubListElement = document.getElementById("club-list");
const quizFormElement = document.getElementById("quiz-form");
const recommendationListElement = document.getElementById("recommendation-list");
const submitQuizButton = document.getElementById("submit-quiz");
const applyForm = document.getElementById("apply-form");
const applyResult = document.getElementById("apply-result");

let questionData = [];
let clubData = [];

async function fetchData(url) {
    const response = await fetch(url);
    return response.json();
}

function renderClubCard(club) {
    const card = document.createElement("div");
    card.className = "card";
    card.innerHTML = `
        <h3>${club.name}</h3>
        <p>${club.description}</p>
        <div class="tag-list">
            ${club.tags.map(tag => `<span class="tag">${tag}</span>`).join("")}
        </div>
        <p><strong>类别：</strong>${club.category}</p>
        <p><strong>招新：</strong>${club.recruitment_period}</p>
        <p><strong>社团ID：</strong>${club.id}</p>
    `;
    return card;
}

function renderClubs(clubs) {
    clubListElement.innerHTML = "";
    clubs.forEach((club) => clubListElement.appendChild(renderClubCard(club)));
}

function renderQuiz(questions) {
    quizFormElement.innerHTML = "";
    questions.forEach((question) => {
        const questionBox = document.createElement("div");
        questionBox.className = "card";
        questionBox.innerHTML = `<h3>${question.text}</h3>`;
        question.options.forEach((option, index) => {
            const optionId = `q-${question.id}-option-${index}`;
            const label = document.createElement("label");
            label.innerHTML = `
                <input type="radio" name="question-${question.id}" value="${option.tag}" id="${optionId}" />
                ${option.label}
            `;
            questionBox.appendChild(label);
        });
        quizFormElement.appendChild(questionBox);
    });
}

async function loadPage() {
    try {
        clubData = await fetchData(`${apiBase}/clubs`);
        questionData = await fetchData(`${apiBase}/questions`);
        renderClubs(clubData);
        renderQuiz(questionData);
    } catch (error) {
        console.error("加载页面数据失败：", error);
        clubListElement.innerHTML = "<p>无法加载社团数据，请确保后端服务已启动。</p>";
    }
}

function getSelectedTags() {
    const selectedTags = [];
    questionData.forEach((question) => {
        const value = document.querySelector(`input[name='question-${question.id}']:checked`);
        if (value) {
            selectedTags.push(value.value);
        }
    });
    return selectedTags;
}

async function handleRecommend() {
    const selectedTags = getSelectedTags();
    if (selectedTags.length < questionData.length) {
        alert("请完成所有兴趣测评题目。");
        return;
    }

    try {
        const response = await fetch(`${apiBase}/recommend`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ tags: selectedTags }),
        });
        const result = await response.json();
        if (response.ok) {
            recommendationListElement.innerHTML = "";
            result.recommendations.forEach((club) => recommendationListElement.appendChild(renderClubCard(club)));
        } else {
            alert(result.error || "推荐服务出错");
        }
    } catch (error) {
        console.error("推荐失败：", error);
        alert("无法连接推荐服务，请检查后端是否运行。");
    }
}

async function handleApply(event) {
    event.preventDefault();
    const name = document.getElementById("applicant-name").value.trim();
    const studentId = document.getElementById("applicant-id").value.trim();
    const clubId = Number(document.getElementById("apply-club-id").value);
    const reason = document.getElementById("apply-reason").value.trim();

    if (!name || !studentId || !clubId) {
        applyResult.textContent = "请填写姓名、学号和社团ID。";
        return;
    }

    try {
        const response = await fetch(`${apiBase}/apply`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name, student_id: studentId, club_id: clubId, reason }),
        });
        const result = await response.json();
        if (response.ok) {
            applyResult.textContent = `报名成功，已提交至 ${result.application.club_name}。`; 
        } else {
            applyResult.textContent = result.error || "报名失败，请重试。";
        }
    } catch (error) {
        console.error("报名失败：", error);
        applyResult.textContent = "报名接口无法访问，请检查后端服务。";
    }
}

submitQuizButton.addEventListener("click", handleRecommend);
applyForm.addEventListener("submit", handleApply);
loadPage();

const api = {
  list: "/api/habits",
  add: "/api/habits",
  toggle: (id) => `/api/habits/${id}/toggle`,
  del: (id) => `/api/habits/${id}`,
};

const habitsList = document.getElementById("habitsList");
const addBtn = document.getElementById("addBtn");
const habitInput = document.getElementById("habitInput");

async function fetchHabits() {
  const res = await fetch(api.list);
  const data = await res.json();
  renderHabits(data);
}

function renderHabits(habits) {
  habitsList.innerHTML = "";
  if (!habits.length) {
    habitsList.innerHTML = "<li style='color:#6b7280'>No habits yet — add one above.</li>";
    return;
  }
  habits.forEach(h => {
    const li = document.createElement("li");
    li.className = "habit-item";

    const left = document.createElement("div");
    left.className = "habit-left";

    const badge = document.createElement("span");
    badge.className = `badge ${h.status === "Done" ? "done" : "pending"}`;
    badge.textContent = h.status;

    const name = document.createElement("div");
    name.className = "habit-name";
    name.textContent = h.name;

    left.appendChild(badge);
    left.appendChild(name);

    const controls = document.createElement("div");
    controls.className = "controls";

    const toggleBtn = document.createElement("button");
    toggleBtn.innerHTML = h.status === "Pending" ? "✅" : "↩️";
    toggleBtn.title = "Toggle status";
    toggleBtn.onclick = async () => {
      await fetch(api.toggle(h._id), { method: "POST" });
      await fetchHabits();
    };

    const delBtn = document.createElement("button");
    delBtn.innerHTML = "🗑️";
    delBtn.title = "Delete habit";
    delBtn.onclick = async () => {
      if (!confirm("Delete this habit?")) return;
      await fetch(api.del(h._id), { method: "DELETE" });
      await fetchHabits();
    };

    controls.appendChild(toggleBtn);
    controls.appendChild(delBtn);

    li.appendChild(left);
    li.appendChild(controls);

    habitsList.appendChild(li);
  });
}

addBtn.onclick = async () => {
  const name = habitInput.value.trim();
  if (!name) return alert("Enter a habit name");
  await fetch(api.add, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
  habitInput.value = "";
  fetchHabits();
};

// load
fetchHabits();

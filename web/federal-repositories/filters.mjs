const form = document.querySelector("#filters");
const count = document.querySelector("#count");
const name = document.querySelector("#filter-name");
const department = document.querySelector("#filter-dept");
const status = document.querySelector("#filter-state");
const rows = [...document.querySelectorAll(".federal-record")];

function update() {
  const term = name.value.trim().toLowerCase();
  let visible = 0;
  for (const row of rows) {
    const matches = (!department.value || row.dataset.dept === department.value)
      && (!status.value || row.dataset.state === status.value)
      && row.textContent.toLowerCase().includes(term);
    row.hidden = !matches;
    if (matches) visible++;
  }
  count.textContent = visible + " of " + rows.length + " repositories shown";
}
form.hidden = false;
count.hidden = false;
form.addEventListener("input", update);
form.addEventListener("submit", event => event.preventDefault());
update();

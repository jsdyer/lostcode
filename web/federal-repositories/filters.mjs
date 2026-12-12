const form = document.querySelector("#filters");
const count = document.querySelector("#count");
const name = document.querySelector("#filter-name");
const department = document.querySelector("#filter-dept");
const status = document.querySelector("#filter-state");
const coverage = document.querySelector("#filter-coverage");
const reset = document.querySelector("#clear-filters");
const bars = [...document.querySelectorAll(".coverage-row")];
const years = [...document.querySelectorAll(".visit-years [data-year]")];
const rows = [...document.querySelectorAll(".federal-record")];
const searchText = new Map(rows.map(row => [row, [...row.querySelectorAll("h2, a[href^='https://github.com/']")]
  .map(item => item.textContent.toLowerCase()).join(" ")]));
let year = "";

function update() {
  const term = name.value.trim().toLowerCase();
  let visible = 0;
  for (const row of rows) {
    const matches = (!department.value || row.dataset.dept === department.value)
      && (!status.value || row.dataset.state === status.value)
      && (!coverage?.value || row.dataset.coverage === coverage.value)
      && (!year || row.dataset.year === year)
      && searchText.get(row).includes(term);
    row.hidden = !matches;
    if (matches) visible++;
  }
  for (const bar of bars) bar.setAttribute("aria-pressed", String(bar.dataset.dept === department.value));
  for (const item of years) item.setAttribute("aria-pressed", String(item.dataset.year === year));
  count.textContent = visible + " of " + rows.length + " listings shown" + (year ? " · Last full visit in " + year : "") +
    (visible ? "" : ". Clear a filter to see more listings.");
  const params = new URLSearchParams();
  for (const [key,value] of Object.entries({dept:department.value, github:status.value, result:coverage?.value, year})) {
    if (value) params.set(key, value);
  }
  history.replaceState(null, "", location.pathname + (params.size ? "?" + params : "") + location.hash);
}

function clear() {
  year = "";
  form.reset();
}
const params = new URLSearchParams(location.search);
for (const [key,field] of [["dept",department],["github",status],["result",coverage]]) {
  if (field && [...field.options].some(option => option.value === params.get(key))) field.value = params.get(key);
}
if (years.some(el => el.dataset.year === params.get("year"))) year = params.get("year");
for (const button of [...bars,...years]) {
  button.disabled = false;
  button.addEventListener("click", () => {
    if (button.dataset.dept) {
      department.value = department.value === button.dataset.dept ? "" : button.dataset.dept;
    } else {
      year = year === button.dataset.year ? "" : button.dataset.year;
      coverage.value = year ? "full" : "";
    }
    update();
    count.focus();
    document.querySelector("#projects").scrollIntoView({block:"start"});
  });
}
for (const link of document.querySelectorAll("a[href^='#repo-']")) {
  link.addEventListener("click", () => { clear(); update(); });
}
if (location.hash.startsWith("#repo-")) clear();
count.tabIndex = -1;
form.hidden = count.hidden = reset.hidden = false;
reset.addEventListener("click", () => { clear(); update(); });
form.addEventListener("input", event => {
  if (event.target === coverage) year = "";
  update();
});
form.addEventListener("submit", event => event.preventDefault());
update();


function sortByProperty(property) {
  return function(a, b) {
    return Number(b[property]) - Number(a[property]);
  };
}

function formatGrantDate(value) {
  if (!value) return "Not provided";
  var dateText = String(value);
  if (/^\d{8}$/.test(dateText)) {
    return dateText.substring(0, 2) + "/" + dateText.substring(2, 4) + "/" + dateText.substring(4);
  }
  return dateText;
}

function renderGrantPanel(panelId, rows, program, heading, emptyMessage, postField, closeField, postLabel, closeLabel, sortRows) {
  var panel = document.getElementById(panelId);
  panel.textContent = "";

  var matchingRows = (rows || []).filter(function(row) {
    return String(row.Code) === String(program);
  });
  if (sortRows) matchingRows.sort(sortRows);

  if (!matchingRows.length) {
    panel.textContent = emptyMessage;
    return;
  }

  var headingElement = document.createElement("b");
  headingElement.textContent = heading;
  panel.appendChild(headingElement);
  panel.appendChild(document.createElement("hr"));

  matchingRows.forEach(function(row) {
    var number = document.createElement("p");
    var link = document.createElement("a");
    link.href = "https://www.grants.gov/search-results-detail/" + encodeURIComponent(row.OpportunityID);
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = row.OpportunityNumber || row.OpportunityID || "View opportunity";
    number.appendChild(link);
    panel.appendChild(number);

    var title = document.createElement("p");
    title.textContent = row.OpportunityTitle || "Untitled opportunity";
    panel.appendChild(title);

    var dates = document.createElement("p");
    dates.textContent = postLabel + ": " + formatGrantDate(row[postField]) +
      "  " + closeLabel + ": " + formatGrantDate(row[closeField]);
    panel.appendChild(dates);
    panel.appendChild(document.createElement("hr"));
  });
}

function UpdateCurrentGrants() {
  var program = document.getElementById("ddlPrograms").value;
  renderGrantPanel(
    "currentDiv", current_grants, program,
    "Current Grant Opportunities",
    "There are no current Grants.gov opportunities listed for this program.",
    "PostDate", "CloseDate", "Post Date", "Close Date"
  );
}

function UpdateHistoryGrants() {
  var program = document.getElementById("ddlPrograms").value;
  renderGrantPanel(
    "historyDiv", closed_grants, program,
    "Grant Opportunity History",
    "There is no Grants.gov opportunity history available for this program.",
    "PostDate", "CloseDate", "Post Date", "Close Date",
    sortByProperty("OpportunityID")
  );
}

function UpdateForecastGrants() {
  var program = document.getElementById("ddlPrograms").value;
  var rows = typeof forecast_grants === "undefined" ? [] : forecast_grants;
  renderGrantPanel(
    "forecastDiv", rows, program,
    "Forecast Grant Opportunities",
    "There are no forecast Grants.gov opportunities listed for this program.",
    "EstimatedSynopsisPostDate", "EstimatedSynopsisCloseDate",
    "Estimated Post Date", "Estimated Close Date"
  );
}

function UpdateObjectives() {

document.getElementById("descDiv").innerHTML = "";
document.getElementById("descDiv").style.whiteSpace = "pre-wrap";

var descprogram = document.getElementById('ddlPrograms').value;

var as=$(cfda_descriptions).filter(function (i,n){return String(n.Code)===String(descprogram)});

if (as.length > 0)  {
document.getElementById("descDiv").innerHTML = "<b>Program Objectives and Description</b><hr>";
}

for (var i=0;i<as.length;i++)
  {
	var objectives = as[i].Objectives.replaceAll("\ufffd", "'");
	
	document.getElementById("descDiv").innerHTML += objectives
}
}

function UpdateEligibility() {

document.getElementById("eligDiv").innerHTML = "";

var eligprogram = document.getElementById('ddlPrograms').value;

var as=$(eligibility).filter(function (i,n){return String(n.Code)===String(eligprogram)});

if (as.length > 0)  {
document.getElementById("eligDiv").innerHTML = "<b>Applicant Eligibility</b><hr>";
}

for (var i=0;i<as.length;i++)
  {
	var applicants = as[i].applicant.replaceAll("\ufffd", "'");
	
	document.getElementById("eligDiv").innerHTML += applicants
}

if (as.length > 0)  {
document.getElementById("eligDiv").innerHTML += "<br><br><br><b>Beneficiary Eligibility</b><hr>";
}

for (var i=0;i<as.length;i++)
  {
	var beneficiaries = as[i].beneficiary.replaceAll("\ufffd", "'");
	
	document.getElementById("eligDiv").innerHTML += beneficiaries
}
}

function UpdateFormula() {

document.getElementById("formulaDiv").innerHTML = "";

var formulaprogram = document.getElementById('ddlPrograms').value;

var as=$(formula).filter(function (i,n){return String(n.Code)===String(formulaprogram)});

// Keep the existing structured JSON display for programs that have legacy formula data.
// Newer programs without that structure use the separate narrative source below.
if (as.length === 0 && typeof formula_narrative !== "undefined") {
	var narrative = formula_narrative.find(function (n) { return String(n.Code) === String(formulaprogram); });
	if (narrative) {
		var narrativeTitle = document.createElement("b");
		narrativeTitle.textContent = "Program Formula and Matching Requirements";
		document.getElementById("formulaDiv").appendChild(narrativeTitle);
		document.getElementById("formulaDiv").appendChild(document.createElement("hr"));
		var narrativeText = document.createElement("div");
		narrativeText.style.whiteSpace = "pre-wrap";
		narrativeText.textContent = narrative.formulaText || "";
		document.getElementById("formulaDiv").appendChild(narrativeText);
	}
	return;
}

if (as.length > 0)  {
document.getElementById("formulaDiv").innerHTML = "<b>Program Formula</b><hr>";
}

for (var i=0;i<as.length;i++)
  {
	var formulas = as[i].typesformula;
	if (formulas === true) {
	document.getElementById("formulaDiv").innerHTML += "This program has a statutory formula."
	}
	else {
	document.getElementById("formulaDiv").innerHTML += "This program has no statutory formula."
	}
	
	var matchings = as[i].typesmatching;
	var matchdesc = (as[i].matchingdescription || "").replaceAll("\ufffd", "'");
	if (matchings === true) {
	document.getElementById("formulaDiv").innerHTML += "<br><br><br><b>Program Matching</b><hr>This program has a requirement that the recipient spend matching funds."
			if (matchdesc != "") {
		document.getElementById("formulaDiv").innerHTML += "<br><br><i>" + matchdesc + "</i>"
		}
	}
	else {
	document.getElementById("formulaDiv").innerHTML += "<br><br><br><b>Program Matching</b><hr>This program has no matching funds requirement."
	}
	
	var moes = as[i].typesmoe;
	var moedesc = (as[i].moedescription || "").replaceAll("\ufffd", "'");
	if (moes === true) {
	document.getElementById("formulaDiv").innerHTML += "<br><br><br><b>Program Maintenance of Effort</b><hr>This program requires that the recipient maintain existing effort in areas covered by the program guidelines."
			if (moedesc != "") {
		document.getElementById("formulaDiv").innerHTML += "<br><br><i>" + moedesc + "</i>"
		}
	}
	else {
	document.getElementById("formulaDiv").innerHTML += "<br><br><br><b>Program Matching</b><hr>This program has no maintenance of effort requirement."
	}
}
}

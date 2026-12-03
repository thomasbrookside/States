
function sortByProperty(property){  
   return function(a,b){  
      if(Number(a[property]) < Number(b[property]))  
         return 1;  
      else if(Number(a[property]) > Number(b[property]))  
         return -1;  
  
      return 0;  
   }  
}

function UpdateCurrentGrants() {

document.getElementById("currentDiv").innerHTML = "";

var program = document.getElementById('ddlPrograms').value;

var as=$(current_grants).filter(function (i,n){return n.Code===program});

if (as.length > 0)  {
document.getElementById("currentDiv").innerHTML = "<b>Current and Forecast Grant Opportunities</b><hr>";
}
else {
document.getElementById("currentDiv").innerHTML = "There are no current <b>Grants.gov</b> opportunities listed for this program.";
}

for (var i=0;i<as.length;i++)
  {
    var item = as[i].Code;
	var title = as[i].OpportunityTitle;
	var op_type = as[i].OpportunityType;
	var op_number = as[i].OpportunityNumber;
	var op_id = as[i].OpportunityID;
	var p_date = as[i].PostDate.substring(0, 2) + '/' + as[i].PostDate.substring(2, 4) + '/' + as[i].PostDate.substring(4, 9);
	var c_date = as[i].CloseDate.substring(0, 2) + '/' + as[i].CloseDate.substring(2, 4) + '/' + as[i].CloseDate.substring(4, 9);;
    var newline = ('<p><a href="https://www.grants.gov/web/grants/view-opportunity.html?oppId=' + op_id + '" target="_blank">' + op_number + '</a></p><p>' + title + '</p><p>Post Date: ' + p_date + ' Close Date: ' + c_date + "</p><hr>");
	
	document.getElementById("currentDiv").innerHTML += newline
}
}

function UpdateHistoryGrants() {

document.getElementById("historyDiv").innerHTML = "";

var histprogram = document.getElementById('ddlPrograms').value;

var asx=$(closed_grants).filter(function (i,n){return n.Code===histprogram});

var as = asx.sort(sortByProperty('OpportunityID'));

if (as.length > 0)  {
document.getElementById("historyDiv").innerHTML = "<b>Grant Opportunity History</b><hr>";
}
else {
document.getElementById("historyDiv").innerHTML = "There is no <b>Grants.gov</b> opportunity history available for this program.";
}

for (var i=0;i<as.length;i++)
  {
    var item = as[i].Code;
	var title = as[i].OpportunityTitle;
	var op_type = as[i].OpportunityType;
	var op_number = as[i].OpportunityNumber;
	var op_id = as[i].OpportunityID;
	var p_date = as[i].PostDate.substring(0, 2) + '/' + as[i].PostDate.substring(2, 4) + '/' + as[i].PostDate.substring(4, 9);
	var c_date = as[i].CloseDate.substring(0, 2) + '/' + as[i].CloseDate.substring(2, 4) + '/' + as[i].CloseDate.substring(4, 9);;
    var newline = ('<p><a href="https://www.grants.gov/web/grants/view-opportunity.html?oppId=' + op_id + '" target="_blank">' + op_number + '</a></p><p>' + title + '</p><p>Post Date: ' + p_date + ' Close Date: ' + c_date + "</p><hr>");
	
	document.getElementById("historyDiv").innerHTML += newline
}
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

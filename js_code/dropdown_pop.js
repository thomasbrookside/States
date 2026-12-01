		function setSelectedIndex(s, valsearch) {

		// Loop through all the items in drop down list

		for (i = 0; i< s.options.length; i++)

		{ 

		if (s.options[i].value == valsearch)

		{

		// Item is found. Set its property and exit

		s.options[i].selected = true;

		break;

		}

		}

		return;

		}

		function PopulateDropDownList() {
 
			var ddlAgencies = document.getElementById("ddlAgencies");
           
            //Add the Options to the DropDownList.
            for (var i = 0; i < agency_select.length; i++) {
                var option = document.createElement("OPTION");
 
                //Set Customer Name in Text part.
                option.innerHTML = (agency_select[i].Parent).substr(0, 75);
 
                //Set CustomerId in Value part.
                option.value = agency_select[i].Shortname;

                //Add the Option element to DropDownList.
                ddlAgencies.options.add(option);
            }
			
			    if (sessionStorage.getItem("agencyStored")){
	
					var agency = sessionStorage.getItem("agencyStored");
					setSelectedIndex(document.getElementById('ddlAgencies'),agency);
					
					}
		}
		
		window.addEventListener("load",PopulateDropDownList,false);
		
		function removeOptions(selectElement) {
			var i, L = selectElement.options.length - 1;
				for(i = L; i >= 0; i--) {
					selectElement.remove(i);
				}
		}
		
		function UpdateSubagencyList() {
		
//		    svg.selectAll('*').remove();
		
		    removeOptions(document.getElementById('ddlSubagencies'));
			removeOptions(document.getElementById('ddlPrograms'));
			
			var select = document.getElementById('ddlSubagencies');
				select.options[select.options.length] = new Option('', '');
			
		    var agency_x = document.getElementById('ddlAgencies').value;
			
			var as=$(subagency_select).filter(function (i,n){return n.Shortname===agency_x});
		
			var ddlSubagencies = document.getElementById('ddlSubagencies');
			
           //Add the Options to the DropDownList.
            for (var i = 0; i < as.length; i++) {
                var option = document.createElement("OPTION");
				
                //Set Customer Name in Text part.
                option.innerHTML = (as[i].SubAgency).substr(0, 75);
 
                //Set CustomerId in Value part.
                option.value = String(as[i].Subkey);

                //Add the Option element to DropDownList.
                ddlSubagencies.options.add(option);

            }	
			
				if (sessionStorage.getItem("subagencyStored")){

					var subagency = sessionStorage.getItem("subagencyStored");
					setSelectedIndex(document.getElementById('ddlSubagencies'),subagency);
				
				}

			window.UpdateMapProgram()
		}
		
		window.addEventListener("load",UpdateSubagencyList,false);

		function UpdateProgramList() {
		
//		    svg.selectAll('*').remove();
			
			removeOptions(document.getElementById('ddlPrograms'));
			
		    var subagency_x = document.getElementById('ddlSubagencies').value;
			
			var asx=$(cfda_select).filter(function (i,n){return n.Subkey===subagency_x});
			
			var select = document.getElementById('ddlPrograms');
				select.options[select.options.length] = new Option('', '');
			
            var ddlPrograms = document.getElementById("ddlPrograms");
           
            //Add the Options to the DropDownList.
            for (var i = 0; i < asx.length; i++) {
                var option = document.createElement("OPTION");
 
                //Set Customer Name in Text part.
                option.innerHTML = (asx[i].Code + ': ' + asx[i].Title.replaceAll("\ufffd", "'")).substr(0, 75);
 
                //Set CustomerId in Value part.
                option.value = asx[i].Code;
				
				option.title = asx[i].Title;

                //Add the Option element to DropDownList.
                ddlPrograms.options.add(option);
            }	
			
				if (sessionStorage.getItem("cfdaStored")){

					var cfda = sessionStorage.getItem("cfdaStored");
					setSelectedIndex(document.getElementById('ddlPrograms'),cfda);
				
				}
			
			window.UpdateMapProgram()

		}
		
		window.addEventListener("load",UpdateProgramList,false);
		
		function UpdateStorage() {
			
			var cfda = document.getElementById('ddlPrograms').value;
			var agency = document.getElementById('ddlAgencies').value;
			var subagency = document.getElementById('ddlSubagencies').value;

			sessionStorage.setItem("agencyStored", agency);
			sessionStorage.setItem("subagencyStored", subagency);
			sessionStorage.setItem("cfdaStored", cfda);
//			document.getElementById("mapDiv").innerHTML = sessionStorage.getItem("agencyStored") + ' ' + sessionStorage.getItem("subagencyStored") + ' ' + sessionStorage.getItem("cfdaStored");

        }

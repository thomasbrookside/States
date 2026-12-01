function UpdateMapProgram() {
	svg.selectAll('*').remove();
	
// Load in my states data!
d3.csv("statesdata.csv", function(data) {
    var cfda = document.getElementById('ddlPrograms').value;
	
    filterdata = data.filter(function(row) {
        return row['Code'] == cfda;
    })
	var dataArray = [];
	for (var d = 0; d < filterdata.length; d++) {
		dataArray.push(parseFloat(filterdata[d].value))
	}
	var minVal = d3.min(dataArray)
	var maxVal = d3.max(dataArray)
	var valgap = (d3.max(dataArray) - d3.min(dataArray)) / 9
	
	var ramp = d3.scaleThreshold().domain([minVal,(minVal + valgap),(minVal + valgap*2),(minVal + valgap*3),(minVal + valgap*4),(minVal + valgap*6),(minVal + valgap*7),(minVal + valgap*8),(minVal + valgap*9),maxVal]).range([lowColor,'#9CD4A4', '#78B97B', '#5D9F59', '#49843E', '#396929', '#2A4E17', '#1D340B',highColor])
	
	// Load GeoJSON data and merge with states data
	d3.json("us-states.json", function(json) {

		// Loop through each state data value in the .csv file
		for (var i = 0; i < filterdata.length; i++) {

													  // Grab State Name
													  var dataState = filterdata[i].state;

													  // Grab data values 
													  var dataValue = filterdata[i].value;
													  var dataFIPS = filterdata[i].FIPS_Code;
													  	  
													  // Find the corresponding state inside the GeoJSON
													  for (var j = 0; j < json.features.length; j++) 	{
																											var jsonState = json.features[j].properties.abbr;

																											if (dataState == jsonState) {

																												  // Copy the data values into the JSON
																												  json.features[j].properties.value = dataValue;
																												  json.features[j].properties.FIPS_Code = dataFIPS;
																												  
																												  // Stop looking through the JSON
																												  break;
																																		}
																										}
													}

		// Bind the data to the SVG and create one path per GeoJSON feature
		svg.selectAll("path")
		  .data(json.features)
		  .enter()
		  .append("path")
		  .attr("d", path)
		  .style("stroke", "lightgrey")
		  .style("stroke-width", "1")
		  .style("fill", function(d) { 
		  
										if (d.properties.value > 0) {
												return ramp(d.properties.value);
																	} 
										else {
												return "#ddd";
											 }
									 }
				)
		  .on("click", function(d) {
			  if (cfda !== '00.001' && d.properties.FIPS_Code) {
			  window.open("countiestsv/counties.html?state=" + d.properties.FIPS_Code + "&cfda=" + cfda , "_self");
			  }
			  else if (cfda !== '00.001') {
			  window.open("countiestsv/counties.html?state=" + d.id + "&cfda=" + cfda , "_self");
			  }
			})
		  .on("mouseover", function(d) {
		  if (d.properties.value > 0) {
						var xPosition = d3.mouse(this)[0];
						var xPosition2 = d3.mouse(this)[0] + 100;
						var yPosition = d3.mouse(this)[1] - 100;
						var yPosition2 = d3.mouse(this)[1] - 65;
						var yPosition3 = d3.mouse(this)[1] - 45;
						
						svg.append("rect")
							.attr("id", "tooltipbox")
							.attr("width", 200)
							.attr("height", 80)
							.attr("fill", "#162907")
							.attr("x", xPosition)
							.attr("y", yPosition)

						svg.append("text")
							.attr("id", "tooltip")
							.attr("x", xPosition2)
							.attr("y", yPosition2)
							.attr("text-anchor", "middle")
							.attr("font-family", "sans-serif")
							.attr("font-size", "16px")
							.attr("font-weight", "bold")
							.attr("fill", "white")
							.text(d.properties.name);
							
						svg.append("text")
							.attr("id", "tooltip2")
							.attr("x", xPosition2)
							.attr("y", yPosition3)
							.attr("text-anchor", "middle")
							.attr("font-family", "sans-serif")
							.attr("font-size", "14px")
							.attr("font-weight", "bold")
							.attr("fill", "white")
							.text('Spending: ' + formatter.format(d.properties.value));


						d3.select(this)
						.style("fill", "darkorange")
						;
					}
			else {
						var xPosition = d3.mouse(this)[0];
						var xPosition2 = d3.mouse(this)[0] + 100;
						var yPosition = d3.mouse(this)[1] - 100;
						var yPosition2 = d3.mouse(this)[1] - 65;
						var yPosition3 = d3.mouse(this)[1] - 45;
						
						svg.append("rect")
							.attr("id", "tooltipbox")
							.attr("width", 200)
							.attr("height", 80)
							.attr("fill", "#162907")
							.attr("x", xPosition)
							.attr("y", yPosition)

						svg.append("text")
							.attr("id", "tooltip")
							.attr("x", xPosition2)
							.attr("y", yPosition2)
							.attr("text-anchor", "middle")
							.attr("font-family", "sans-serif")
							.attr("font-size", "16px")
							.attr("font-weight", "bold")
							.attr("fill", "white")
							.text(d.properties.name);
							
						svg.append("text")
							.attr("id", "tooltip2")
							.attr("x", xPosition2)
							.attr("y", yPosition3)
							.attr("text-anchor", "middle")
							.attr("font-family", "sans-serif")
							.attr("font-size", "14px")
							.attr("font-weight", "bold")
							.attr("fill", "white")
							.text('Spending: ' + formatter.format(0));


						d3.select(this)
						.style("fill", "darkorange")
						;
					}
					})
					.on("mouseout", function(d) {
						d3.select("#tooltip").remove();
						d3.select("#tooltip2").remove();
						d3.select("#tooltipbox").remove();

						d3.select(this)
						.transition()
						.duration(250)
						.style("fill", function(d) { 
		  
							  if (d.properties.value > 0) {
							return ramp(d.properties.value);
						} else {
							return "#ddd";
						}
		  });



				})
					;
  });
});


}

function UpdateMapProgram() {
    svg.selectAll('*').remove();

    var cfda = document.getElementById('ddlPrograms').value;
    var model = document.getElementById('ddlSpendingModel').value || 'total';

    // Load state spending data and ACS state population data.
    d3.csv("statesdata.csv", function(csvError, data) {
        if (csvError) {
            console.error("Unable to load statesdata.csv:", csvError);
            return;
        }

        d3.json("js_data/acs_states.json", function(error, populationData) {
            if (error) {
                console.error("Unable to load js_data/acs_states.json:", error);
                return;
            }

            var filterdata = data.filter(function(row) {
                return row['Code'] == cfda;
            });

            // Index ACS total population (S0101_C01_001E) by two-digit state FIPS.
            var populationByState = {};
            populationData.forEach(function(row) {
                populationByState[String(row.state).padStart(2, '0')] =
                    Number(row.S0101_C01_001E);
            });

            var mapData = filterdata.map(function(row) {
                var totalSpending = Number(row.value);
                var fips = String(row.FIPS_Code || '').padStart(2, '0');
                var population = populationByState[fips];
                var displayedValue = totalSpending;

                if (model === 'percapita') {
                    displayedValue = population > 0 ? totalSpending / population : null;
                }

                return {
                    state: row.state,
                    FIPS_Code: row.FIPS_Code,
                    value: displayedValue
                };
            });

            var dataArray = mapData
                .map(function(row) { return row.value; })
                .filter(function(value) { return value !== null && isFinite(value); });

            if (!dataArray.length) {
                console.error("No valid spending values were found for the selected program.");
                return;
            }

            var minVal = d3.min(dataArray);
            var maxVal = d3.max(dataArray);
            var valgap = (maxVal - minVal) / 9;

            var ramp = d3.scaleThreshold()
                .domain([
                    minVal,
                    minVal + valgap,
                    minVal + valgap * 2,
                    minVal + valgap * 3,
                    minVal + valgap * 4,
                    minVal + valgap * 6,
                    minVal + valgap * 7,
                    minVal + valgap * 8,
                    minVal + valgap * 9,
                    maxVal
                ])
                .range(['#ddd', '#9CD4A4', '#78B97B', '#5D9F59', '#49843E', '#396929', '#2A4E17', '#1D340B', '#162907']);

            d3.json("us-states.json", function(error, json) {
                if (error) {
                    console.error("Unable to load us-states.json:", error);
                    return;
                }

                // Match each spending record to its GeoJSON state by abbreviation.
                for (var i = 0; i < mapData.length; i++) {
                    var dataState = mapData[i].state;
                    for (var j = 0; j < json.features.length; j++) {
                        if (dataState == json.features[j].properties.abbr) {
                            json.features[j].properties.value = mapData[i].value;
                            json.features[j].properties.FIPS_Code = mapData[i].FIPS_Code;
                            break;
                        }
                    }
                }

                var spendingLabel = model === 'percapita' ? 'Per Capita Spending' : 'Total Spending';

                svg.selectAll('path')
                    .data(json.features)
                    .enter()
                    .append('path')
                    .attr('d', path)
                    .style('stroke', 'lightgrey')
                    .style('stroke-width', '1')
                    .style('fill', function(d) {
                        return d.properties.value > 0 ? ramp(d.properties.value) : '#ddd';
                    })
                    .on('click', function(d) {
                        // Use the FIPS code from the spending data, falling back to the GeoJSON id,
                        // and pass the selected model so counties.html opens with it preselected.
                        var fips = d.properties.FIPS_Code || d.id;
                        if (cfda !== '00.001' && fips) {
                            window.open('countiestsv/counties.html?state=' + fips + '&cfda=' + cfda + '&model=' + model, '_self');
                        }
                    })
                    .on('mouseover', function(d) {
                        var mouse = d3.mouse(this);
                        var xPosition = mouse[0];
                        var yPosition = mouse[1] - 100;
                        var yPosition2 = mouse[1] - 65;
                        var yPosition3 = mouse[1] - 45;
                        var value = d.properties.value;
                        var displayText = value !== undefined && value !== null && isFinite(value)
                            ? formatter.format(Math.round(value))
                            : 'Not available';

                        var tooltipText = svg.append('text')
                            .attr('id', 'tooltip')
                            .attr('x', xPosition)
                            .attr('y', yPosition2)
                            .attr('text-anchor', 'middle')
                            .attr('font-family', 'sans-serif')
                            .attr('font-size', '16px')
                            .attr('font-weight', 'bold')
                            .attr('fill', 'white')
                            .text(d.properties.name);

                        var tooltipText2 = svg.append('text')
                            .attr('id', 'tooltip2')
                            .attr('x', xPosition)
                            .attr('y', yPosition3)
                            .attr('text-anchor', 'middle')
                            .attr('font-family', 'sans-serif')
                            .attr('font-size', '14px')
                            .attr('font-weight', 'bold')
                            .attr('fill', 'white')
                            .text(spendingLabel + ': ' + displayText);

                        // Size the tooltip to fit its longer text line, with 20px
                        // of padding on each side.
                        var tooltipWidth = Math.max(
                            tooltipText.node().getComputedTextLength(),
                            tooltipText2.node().getComputedTextLength()
                        ) + 40;

                        // Keep the tooltip inside the map SVG horizontally.
                        var svgWidth = +svg.attr('width');
                        var tooltipX = Math.max(0, Math.min(xPosition, svgWidth - tooltipWidth));
                        var tooltipCenter = tooltipX + tooltipWidth / 2;

                        tooltipText.attr('x', tooltipCenter);
                        tooltipText2.attr('x', tooltipCenter);

                        svg.insert('rect', '#tooltip')
                            .attr('id', 'tooltipbox')
                            .attr('width', tooltipWidth)
                            .attr('height', 80)
                            .attr('fill', '#162907')
                            .attr('x', tooltipX)
                            .attr('y', yPosition);

                        d3.select(this).style('fill', 'darkorange');
                    })
                    .on('mouseout', function(d) {
                        d3.select('#tooltip').remove();
                        d3.select('#tooltip2').remove();
                        d3.select('#tooltipbox').remove();

                        d3.select(this)
                            .transition()
                            .duration(250)
                            .style('fill', function(d) {
                                return d.properties.value > 0 ? ramp(d.properties.value) : '#ddd';
                            });
                    });
            });
        });
    });
}
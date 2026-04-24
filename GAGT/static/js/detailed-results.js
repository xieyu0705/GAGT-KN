document.addEventListener('DOMContentLoaded', function() {
    console.log('Detailed results script loaded');

    // Handle methodology explanation toggle
    const methodologyTitle = document.querySelector('.methodology-explanation h4');
    const methodologyDetails = document.querySelector('.methodology-details');

    if (methodologyTitle && methodologyDetails) {
        methodologyTitle.addEventListener('click', function() {
            methodologyDetails.classList.toggle('expanded');
            const toggleIcon = methodologyTitle.querySelector('.toggle-icon');

            if (methodologyDetails.classList.contains('expanded')) {
                toggleIcon.className = 'fas fa-chevron-up toggle-icon';
            } else {
                toggleIcon.className = 'fas fa-chevron-down toggle-icon';
            }
        });
    }

    // Draw closeness chart first to ensure it's displayed
    createClosenessChart();

    // Fill all tables and displays with data
    fillOriginalScoresTable();
    fillNormalizedMatrixTable();
    fillStandardWeights();
    fillWeightedMatrixTable();
    fillGreyRelationTable();
    fillTOPSISDistancesTable();
    fillStandardScoresTable();
    fillFinalResults();
    setOptimumScore();

    // Handle download calculation button
    const downloadCalculationBtn = document.getElementById('download-calculation');
    if (downloadCalculationBtn) {
        downloadCalculationBtn.addEventListener('click', function() {
            // Show loading state
            downloadCalculationBtn.disabled = true;
            downloadCalculationBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Generating...';

            // Simulate PDF generation
            setTimeout(() => {
                // Create a virtual download link
                const link = document.createElement('a');
                link.href = '#';
                link.download = 'AHP_GRA_TOPSIS_Calculations.pdf';
                link.click();

                // Restore button state
                downloadCalculationBtn.disabled = false;
                downloadCalculationBtn.innerHTML = '<i class="fas fa-download"></i> Download Calculations';

                // Show success message
                const message = document.createElement('div');
                message.className = 'success-message';
                message.textContent = 'Calculation report generated and downloading';
                downloadCalculationBtn.parentNode.insertBefore(message, downloadCalculationBtn.nextSibling);

                // Remove message after 3 seconds
                setTimeout(() => {
                    message.remove();
                }, 3000);
            }, 2000);
        });
    }

    // Function to create closeness chart
    function createClosenessChart() {

        const ctx = document.getElementById('closenessChart');
        if (!ctx) {
            console.error('Canvas element for chart not found');
            return;
        }

        console.log('Creating closeness chart...');

        // Prepare data for the chart
        const standardLabels = ["Functionality", "Privacy", "Human-friendly", "Environmental Adaptability"];
        const designNames = ["Design 1", "Design 2", "Design 3"];
        const designColors = ['#3498db', '#2ecc71', '#e74c3c'];

        // Data from the paper for the three designs across four standards
        const chartData = [
            [0.597, 0.260, 0.401, 0.672],  // Design 1
            [0.783, 0.093, 0.680, 0.233],  // Design 2
            [0.339, 1.000, 0.276, 0.290]   // Design 3
        ];

        // Create datasets for the chart
        const datasets = [];
        for (let i = 0; i < 3; i++) {
            datasets.push({
                label: designNames[i],
                data: chartData[i],
                borderColor: designColors[i],
                backgroundColor: 'transparent',
                tension: 0.4,
                pointBackgroundColor: designColors[i],
                pointRadius: 5,
                pointHoverRadius: 7
            });
        }

        // Create the chart
        try {
            new Chart(ctx, {
                type: 'line',
                data: {
                    labels: standardLabels,
                    datasets: datasets
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        title: {
                            display: true,
                            text: 'Design Closeness Degree Comparison',
                            font: {
                                size: 16
                            }
                        },
                        legend: {
                            position: 'top',
                            labels: {
                                usePointStyle: true,
                                font: {
                                    size: 12
                                }
                            }
                        },
                        tooltip: {
                            mode: 'index',
                            intersect: false
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            max: 1.2,
                            title: {
                                display: true,
                                text: 'Closeness Degree',
                                font: {
                                    size: 14
                                }
                            }
                        },
                        x: {
                            title: {
                                display: true,
                                text: 'Evaluation Standards',
                                font: {
                                    size: 14
                                }
                            }
                        }
                    },
                    elements: {
                        line: {
                            borderWidth: 2
                        }
                    }
                }
            });
            console.log('Chart created successfully');
        } catch (error) {
            console.error('Error creating chart:', error);
        }
    }

    // Functions to fill each table with data
    function fillOriginalScoresTable() {
        const table = document.getElementById('originalScoresTable');
        if (!table) return;

        const tbody = table.querySelector('tbody');
        tbody.innerHTML = '';

        // Data from Table 7 in the paper
        const standardNames = ["Functionality", "Privacy", "Human-friendly", "Environmental Adaptability"];
        const indicatorSets = {
            "Functionality": ["X1", "X2", "X3", "X4"],
            "Privacy": ["X5", "X6", "X7", "X8"],
            "Human-friendly": ["X9", "X10", "X11", "X12"],
            "Environmental Adaptability": ["X13", "X14", "X15", "X16"]
        };

        // Values from the paper
        const scores = {
            "Functionality": {
                "X1": [6.50, 5.30, 5.18, 6.50],
                "X2": [5.64, 5.68, 5.44, 5.68],
                "X3": [5.40, 5.66, 5.16, 5.66],
                "X4": [5.48, 5.44, 5.70, 5.70]
            },
            "Privacy": {
                "X5": [5.88, 5.62, 5.48, 5.88],
                "X6": [5.80, 5.54, 5.36, 5.80],
                "X7": [5.58, 5.94, 5.58, 5.94],
                "X8": [5.46, 5.30, 5.78, 5.78]
            },
            "Human-friendly": {
                "X9": [5.78, 5.38, 5.96, 5.96],
                "X10": [5.36, 5.52, 5.90, 5.90],
                "X11": [5.80, 5.74, 5.70, 5.80],
                "X12": [5.60, 5.48, 5.62, 5.62]
            },
            "Environmental Adaptability": {
                "X13": [5.62, 5.64, 5.50, 5.64],
                "X14": [5.44, 5.66, 5.68, 5.68],
                "X15": [5.64, 5.48, 5.22, 5.64],
                "X16": [6.06, 5.92, 5.36, 6.06]
            }
        };

        // For each standard and its indicators
        standardNames.forEach(standard => {
            const indicators = indicatorSets[standard];

            // Add a header row for the standard
            const standardRow = document.createElement('tr');
            standardRow.className = 'standard-header';
            standardRow.innerHTML = `<td colspan="5"><strong>${standard}</strong></td>`;
            tbody.appendChild(standardRow);

            // Add rows for each indicator
            indicators.forEach(indicator => {
                const score = scores[standard][indicator];
                const row = document.createElement('tr');

                row.innerHTML = `
                    <td>${indicator}</td>
                    <td>${score[0].toFixed(2)}</td>
                    <td>${score[1].toFixed(2)}</td>
                    <td>${score[2].toFixed(2)}</td>
                    <td>${score[3].toFixed(2)}</td>
                `;

                tbody.appendChild(row);
            });
        });
    }

    function fillNormalizedMatrixTable() {
        const table = document.getElementById('normalizedMatrixTable');
        if (!table) return;

        const tbody = table.querySelector('tbody');
        tbody.innerHTML = '';

        // Sample normalized matrix data
        const standardNames = ["Functionality", "Privacy", "Human-friendly", "Environmental Adaptability"];
        const normalizedValues = [
            [0.58, 0.57, 0.55],
            [0.62, 0.59, 0.57],
            [0.60, 0.58, 0.63],
            [0.61, 0.62, 0.56]
        ];

        standardNames.forEach((standard, index) => {
            const row = document.createElement('tr');

            row.innerHTML = `
                <td>${standard}</td>
                <td>${normalizedValues[index][0].toFixed(2)}</td>
                <td>${normalizedValues[index][1].toFixed(2)}</td>
                <td>${normalizedValues[index][2].toFixed(2)}</td>
            `;

            tbody.appendChild(row);
        });
    }

    function fillStandardWeights() {
        const weightBox = document.getElementById('standardWeights');
        if (!weightBox) return;

        // Standard weights from the paper
        const standardWeights = [0.47236, 0.21743, 0.22789, 0.08233];

        // Format weights as a LaTeX matrix
        weightBox.innerHTML = `
            <div class="weight-formula">
                <span>\\[ W = \\begin{pmatrix} ${standardWeights[0].toFixed(5)} \\\\ ${standardWeights[1].toFixed(5)} \\\\ ${standardWeights[2].toFixed(5)} \\\\ ${standardWeights[3].toFixed(5)} \\end{pmatrix} \\]</span>
            </div>
            <div class="weight-explanation">
                <p>Where: W1 = Functionality, W2 = Privacy, W3 = Human-friendly, W4 = Environmental Adaptability</p>
            </div>
        `;

        // Trigger MathJax to process the new content
        if (window.MathJax) {
            window.MathJax.typesetPromise && window.MathJax.typesetPromise();
        }
    }

    function fillWeightedMatrixTable() {
        const table = document.getElementById('weightedMatrixTable');
        if (!table) return;

        const tbody = table.querySelector('tbody');
        tbody.innerHTML = '';

        // Weighted matrix data from the paper (D matrices)
        const standardNames = ["Functionality", "Privacy", "Human-friendly", "Environmental Adaptability"];
        const weightedValues = [
            [0.139, 0.115, 0.114],
            [0.026, 0.025, 0.025],
            [0.116, 0.110, 0.123],
            [0.110, 0.112, 0.110]
        ];

        standardNames.forEach((standard, index) => {
            const row = document.createElement('tr');

            row.innerHTML = `
                <td>${standard}</td>
                <td>${weightedValues[index][0]}</td>
                <td>${weightedValues[index][1]}</td>
                <td>${weightedValues[index][2]}</td>
            `;

            tbody.appendChild(row);
        });
    }

    function fillGreyRelationTable() {
        const table = document.getElementById('greRelationTable');
        if (!table) return;

        const tbody = table.querySelector('tbody');
        tbody.innerHTML = '';

        // Grey relation coefficients from the paper
        const greValues = [
            [0.597, 0.260, 0.401, 0.672],  // Design 1
            [0.783, 0.093, 0.680, 0.233],  // Design 2
            [0.339, 1.000, 0.276, 0.290]   // Design 3
        ];

        // Add rows for each design
        for (let i = 0; i < 3; i++) {
            const row = document.createElement('tr');

            row.innerHTML = `
                <td>Design ${i+1}</td>
                <td>${greValues[i][0].toFixed(3)}</td>
                <td>${greValues[i][1].toFixed(3)}</td>
                <td>${greValues[i][2].toFixed(3)}</td>
                <td>${greValues[i][3].toFixed(3)}</td>
            `;

            tbody.appendChild(row);
        }
    }

    function fillTOPSISDistancesTable() {
        const table = document.getElementById('topsisDistancesTable');
        if (!table) return;

        const tbody = table.querySelector('tbody');
        tbody.innerHTML = '';

        // TOPSIS distances and closeness values
        const distanceValues = [
            [0.326, 0.431, 0.569],  // Design 1: d+, d-, C
            [0.212, 0.546, 0.720],  // Design 2: d+, d-, C
            [0.438, 0.378, 0.463]   // Design 3: d+, d-, C
        ];

        // Add rows for each design
        for (let i = 0; i < 3; i++) {
            const row = document.createElement('tr');

            row.innerHTML = `
                <td>Design ${i+1}</td>
                <td>${distanceValues[i][0].toFixed(3)}</td>
                <td>${distanceValues[i][1].toFixed(3)}</td>
                <td>${distanceValues[i][2].toFixed(3)}</td>
            `;

            tbody.appendChild(row);
        }
    }

    function fillStandardScoresTable() {
        const table = document.getElementById('standardScoresTable');
        if (!table) return;

        const tbody = table.querySelector('tbody');
        tbody.innerHTML = '';

        // Standard scores data from the paper (U matrices)
        const scores = [
            [0.597, 0.260, 0.401, 0.672],  // Design 1
            [0.783, 0.093, 0.680, 0.233],  // Design 2
            [0.339, 1.000, 0.276, 0.290]   // Design 3
        ];

        // Add rows for each design
        for (let i = 0; i < 3; i++) {
            const row = document.createElement('tr');

            row.innerHTML = `
                <td>Design ${i+1}</td>
                <td>${scores[i][0].toFixed(3)}</td>
                <td>${scores[i][1].toFixed(3)}</td>
                <td>${scores[i][2].toFixed(3)}</td>
                <td>${scores[i][3].toFixed(3)}</td>
            `;

            tbody.appendChild(row);
        }
    }

    function fillFinalResults() {
        const resultsDiv = document.getElementById('finalResults');
        if (!resultsDiv) return;

        // Final results from the paper
        const finalScores = [0.48524037, 0.56422696, 0.46433338];

        // Format the final result vector as a LaTeX matrix
        resultsDiv.innerHTML = `
            <div class="result-formula">
                <span>\\[ F = W \\times U = \\begin{pmatrix} ${finalScores[0].toFixed(8)} \\\\ ${finalScores[1].toFixed(8)} \\\\ ${finalScores[2].toFixed(8)} \\end{pmatrix} \\]</span>
            </div>
            <div class="result-table">
                <table class="calculation-table">
                    <thead>
                        <tr>
                            <th>Design</th>
                            <th>GRA-TOPSIS Score</th>
                            <th>Rank</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td>Design 1</td>
                            <td>${finalScores[0].toFixed(8)}</td>
                            <td>2</td>
                        </tr>
                        <tr class="optimal-row">
                            <td>Design 2</td>
                            <td>${finalScores[1].toFixed(8)}</td>
                            <td>1</td>
                        </tr>
                        <tr>
                            <td>Design 3</td>
                            <td>${finalScores[2].toFixed(8)}</td>
                            <td>3</td>
                        </tr>
                    </tbody>
                </table>
            </div>
        `;

        // Trigger MathJax to process the new content
        if (window.MathJax) {
            window.MathJax.typesetPromise && window.MathJax.typesetPromise();
        }
    }

    function setOptimumScore() {
        const scoreSpan = document.getElementById('optimumScore');
        if (scoreSpan) {
            scoreSpan.textContent = `0.5642`;
        }
    }
});
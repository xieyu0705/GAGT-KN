document.addEventListener('DOMContentLoaded', function() {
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

    // Create closeness chart
    createClosenessChart();

    // Handle download report button
    const downloadReportBtn = document.getElementById('download-report');
    if (downloadReportBtn) {
        downloadReportBtn.addEventListener('click', function() {
            // Show loading state
            downloadReportBtn.disabled = true;
            downloadReportBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Generating PDF...';

            // Simulate PDF generation
            setTimeout(() => {
                // Create a mock PDF download
                const link = document.createElement('a');
                link.href = '#'; // In a real app, this would be a generated PDF URL
                link.download = 'design_evaluation_report.pdf';
                link.click();

                // Reset button
                downloadReportBtn.disabled = false;
                downloadReportBtn.innerHTML = '<i class="fas fa-download"></i> Download Report';

                // Show success message
                const message = document.createElement('div');
                message.className = 'success-message';
                message.textContent = 'Report generated successfully';
                downloadReportBtn.parentNode.insertBefore(message, downloadReportBtn.nextSibling);

                // Remove message after 3 seconds
                setTimeout(() => {
                    message.remove();
                }, 3000);
            }, 2000);
        });
    }

    // Handle start new design button
    const startNewBtn = document.getElementById('start-new');
    if (startNewBtn) {
        startNewBtn.addEventListener('click', function() {
            window.location.href = '/';
        });
    }

    // Function to create the closeness chart
    function createClosenessChart() {
        const ctx = document.getElementById('closenessChart');
        if (!ctx) {
            console.error('Canvas element not found');
            return;
        }

        console.log('Creating closeness chart...');

        // Define standard labels
        const standardLabels = ["Functionality", "Privacy", "Human-friendly", "Environmental Adaptability"];

        // Define design data - using the closenessData defined in the HTML
        const designNames = ["Design 1", "Design 2", "Design 3"];
        const designColors = ['#3498db', '#2ecc71', '#e74c3c'];

        // Prepare datasets for the chart
        const datasets = [];
        for (let i = 0; i < 3; i++) {
            datasets.push({
                label: designNames[i],
                data: closenessData[`U${i+1}`],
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
});
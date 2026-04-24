document.addEventListener('DOMContentLoaded', function() {
    // Initialize all score inputs
    const scoreInputs = document.querySelectorAll('.score-input');

    // Add validation to score inputs
    scoreInputs.forEach(input => {
        // Validate on input change
        input.addEventListener('input', function() {
            validateScoreInput(this);
        });

        // Validate on blur
        input.addEventListener('blur', function() {
            validateScoreInput(this);
        });

        // Add visual feedback on focus
        input.addEventListener('focus', function() {
            this.closest('td').classList.add('active');
        });

        input.addEventListener('blur', function() {
            this.closest('td').classList.remove('active');
        });
    });

    // Function to validate score input
    function validateScoreInput(input) {
        // Convert to number
        const value = parseFloat(input.value);

        // Check if value is within valid range
        if (isNaN(value) || value < 1 || value > 10) {
            input.classList.add('invalid');

            // Show error message
            let errorMsg = input.parentNode.querySelector('.input-error');
            if (!errorMsg) {
                errorMsg = document.createElement('div');
                errorMsg.className = 'input-error';
                input.parentNode.appendChild(errorMsg);
            }
            errorMsg.textContent = 'Score must be between 1 and 10';

            return false;
        } else {
            input.classList.remove('invalid');

            // Remove error message if exists
            const errorMsg = input.parentNode.querySelector('.input-error');
            if (errorMsg) {
                errorMsg.remove();
            }

            return true;
        }
    }

    // Add visual cues for score values
    scoreInputs.forEach(input => {
        input.addEventListener('input', function() {
            updateScoreColor(this);
        });

        // Initialize score colors
        updateScoreColor(input);
    });

    // Function to update score color based on value
    function updateScoreColor(input) {
        // Remove existing color classes
        input.classList.remove('score-low', 'score-medium', 'score-high');

        const value = parseFloat(input.value);
        if (!isNaN(value)) {
            if (value < 4) {
                input.classList.add('score-low');
            } else if (value < 7) {
                input.classList.add('score-medium');
            } else {
                input.classList.add('score-high');
            }
        }
    }

    // Handle save scores button
    const saveScoresBtn = document.getElementById('save-scores');
    if (saveScoresBtn) {
        saveScoresBtn.addEventListener('click', function() {
            // Validate all inputs before saving
            let allValid = true;
            scoreInputs.forEach(input => {
                if (!validateScoreInput(input)) {
                    allValid = false;
                }
            });

            if (!allValid) {
                // Show error message
                alert('Please correct the invalid scores before saving.');
                return;
            }

            // Collect all scores
            const evaluationData = collectScores();

            // Save to server
            fetch('/save-image-evaluation', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(evaluationData),
            })
            .then(response => response.json())
            .then(data => {
                if (data.status === 'success') {
                    // Show success message
                    const message = document.createElement('div');
                    message.className = 'success-message';
                    message.textContent = 'Scores saved successfully';
                    saveScoresBtn.parentNode.insertBefore(message, saveScoresBtn.nextSibling);

                    // Remove message after 3 seconds
                    setTimeout(() => {
                        message.remove();
                    }, 3000);
                }
            })
            .catch(error => {
                console.error('Error saving scores:', error);
                alert('Error saving scores. Please try again.');
            });
        });
    }

    // Function to collect all scores
    function collectScores() {
        const designs = {};

        // Get all score inputs
        document.querySelectorAll('.score-input').forEach(input => {
            // Parse name to get design ID, standard, and indicator
            // Format: score_designID_standard_indicator
            const nameParts = input.name.split('_');
            const designId = nameParts[1];
            const standard = nameParts[2];
            const indicator = nameParts[3];

            // Create nested structure if not exists
            if (!designs[designId]) {
                designs[designId] = {};
            }
            if (!designs[designId][standard]) {
                designs[designId][standard] = {};
            }

            // Store score
            designs[designId][standard][indicator] = parseFloat(input.value);
        });

        return {
            designs: designs,
            timestamp: new Date().toISOString()
        };
    }

    // Handle calculate final evaluation button
    const calculateFinalBtn = document.getElementById('calculate-final');
    if (calculateFinalBtn) {
        calculateFinalBtn.addEventListener('click', function() {
            // Save scores first
            saveScoresBtn.click();

            // Wait for save to complete
            setTimeout(() => {
                // Redirect to final evaluation page
                window.location.href = '/final-evaluation';
            }, 500);
        });
    }

    // Add quick score buttons
    document.querySelectorAll('.indicator-row').forEach(row => {
        const tdCells = row.querySelectorAll('td');

        // Skip the first two cells (indicator name and weight)
        for (let i = 2; i < tdCells.length; i++) {
            const td = tdCells[i];
            const input = td.querySelector('.score-input');

            if (input) {
                // Add quick score buttons
                const quickScores = document.createElement('div');
                quickScores.className = 'quick-scores';

                // Add buttons for low, medium, high
                [3, 5, 8].forEach(score => {
                    const btn = document.createElement('button');
                    btn.type = 'button';
                    btn.className = 'quick-score-btn';
                    btn.textContent = score;
                    btn.title = score === 3 ? 'Low' : (score === 5 ? 'Medium' : 'High');

                    btn.addEventListener('click', function() {
                        input.value = score;
                        updateScoreColor(input);
                    });

                    quickScores.appendChild(btn);
                });

                td.appendChild(quickScores);
            }
        }
    });

    // Add keyboard navigation for scores matrix
    document.addEventListener('keydown', function(e) {
        // Only handle if an input is focused
        const activeInput = document.activeElement;
        if (!activeInput || !activeInput.classList.contains('score-input')) {
            return;
        }

        // Get current position
        const currentCell = activeInput.closest('td');
        const currentRow = currentCell.closest('tr');

        // Handle arrow keys
        switch (e.key) {
            case 'ArrowUp':
                navigateToInput(currentCell, currentRow.previousElementSibling);
                e.preventDefault();
                break;
            case 'ArrowDown':
                navigateToInput(currentCell, currentRow.nextElementSibling);
                e.preventDefault();
                break;
            case 'ArrowLeft':
                navigateToInput(currentCell.previousElementSibling, currentRow);
                e.preventDefault();
                break;
            case 'ArrowRight':
                navigateToInput(currentCell.nextElementSibling, currentRow);
                e.preventDefault();
                break;
        }
    });

    // Function to navigate to next input
    function navigateToInput(targetCell, targetRow) {
        // Skip if target cell or row is null
        if (!targetCell || !targetRow) return;

        // Skip standard rows (header rows)
        if (targetRow.classList.contains('standard-row')) {
            if (targetRow.classList.contains('standard-row')) {
                // If moving to a standard row, move to the next/prev row
                if (targetRow.nextElementSibling) {
                    navigateToInput(targetCell, targetRow.nextElementSibling);
                } else if (targetRow.previousElementSibling) {
                    navigateToInput(targetCell, targetRow.previousElementSibling);
                }
            }
            return;
        }

        // Find input in target cell
        const input = targetCell.querySelector('.score-input');
        if (input) {
            input.focus();
        }
    }
});
document.addEventListener('DOMContentLoaded', function() {
    // Get all matrix input fields
    const matrixInputs = document.querySelectorAll('.matrix-input');

    // Setup reciprocal value updating
    matrixInputs.forEach(input => {
        input.addEventListener('change', function() {
            updateReciprocalValue(this);
        });
    });

    // Function to update the reciprocal value
    function updateReciprocalValue(input) {
        // Get the current input's name to find its reciprocal pair
        const nameParts = input.name.split('_');

        let reciprocalName;
        if (nameParts[0] === 'standard') {
            // For standard matrix: standard_A_B -> standard_B_A
            reciprocalName = `standard_${nameParts[2]}_${nameParts[1]}`;
        } else if (nameParts[0] === 'indicator') {
            // For indicator matrix: indicator_Standard_A_B -> indicator_Standard_B_A
            reciprocalName = `indicator_${nameParts[1]}_${nameParts[3]}_${nameParts[2]}`;
        }

        // Find the reciprocal input element
        const reciprocalInput = document.querySelector(`input[name="${reciprocalName}"]`);
        if (!reciprocalInput) return;

        // Calculate and set the reciprocal value
        const value = input.value.trim();

        // Handle fraction values like "1/3"
        if (value.includes('/')) {
            const [numerator, denominator] = value.split('/');
            if (!isNaN(numerator) && !isNaN(denominator) && denominator !== '0') {
                reciprocalInput.value = `${denominator}/${numerator}`;
            }
        }
        // Handle decimal values
        else if (!isNaN(value) && value !== '0') {
            // Check if it's already a fraction in decimal form
            if (value.includes('.')) {
                const decimalValue = parseFloat(value);
                if (decimalValue !== 0) {
                    reciprocalInput.value = (1 / decimalValue).toFixed(4);
                }
            } else {
                reciprocalInput.value = `1/${value}`;
            }
        }
    }

    // Handle save evaluation button
    const saveEvaluationBtn = document.getElementById('save-evaluation');
    if (saveEvaluationBtn) {
        saveEvaluationBtn.addEventListener('click', function() {
            // Collect standard matrix data
            const standardMatrix = collectMatrixData('standards-matrix');

            // Collect indicator matrices data
            const indicatorMatrices = {};
            document.querySelectorAll('[id^="indicators-matrix-"]').forEach(table => {
                const standard = table.id.replace('indicators-matrix-', '');
                indicatorMatrices[standard] = collectMatrixData(table.id);
            });

            // Create evaluation data object
            const evaluationData = {
                standard_matrix: standardMatrix,
                indicator_matrices: indicatorMatrices
            };

            // Save evaluation data to server
            fetch('/save-expert-evaluation', {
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
                    message.textContent = 'Evaluation saved successfully';
                    saveEvaluationBtn.parentNode.insertBefore(message, saveEvaluationBtn.nextSibling);

                    // Remove message after 3 seconds
                    setTimeout(() => {
                        message.remove();
                    }, 3000);
                }
            })
            .catch(error => {
                console.error('Error saving evaluation:', error);
            });
        });
    }

    // Function to collect matrix data from a table
    function collectMatrixData(tableId) {
        const table = document.getElementById(tableId);
        if (!table) return {};

        const matrix = {};

        // Get headers (criteria names)
        const headers = [];
        table.querySelectorAll('thead th').forEach((th, index) => {
            if (index > 0) { // Skip the first empty header
                headers.push(th.textContent.trim());
            }
        });

        // Get row headers and values
        table.querySelectorAll('tbody tr').forEach((tr, rowIndex) => {
            const rowHeader = tr.querySelector('th').textContent.trim();
            matrix[rowHeader] = {};

            tr.querySelectorAll('td input').forEach((input, colIndex) => {
                const colHeader = headers[colIndex];
                matrix[rowHeader][colHeader] = input.value.trim();
            });
        });

        return matrix;
    }

    // Handle calculate weights button
    const calculateWeightsBtn = document.getElementById('calculate-weights');
    if (calculateWeightsBtn) {
        calculateWeightsBtn.addEventListener('click', function() {
            // Save evaluation first
            saveEvaluationBtn.click();

            // Redirect to weight calculation page
            setTimeout(() => {
                window.location.href = '/calculate-weights';
            }, 500);
        });
    }

    // Validate input on focus out
    matrixInputs.forEach(input => {
        input.addEventListener('focusout', function() {
            validateInput(this);
        });
    });

    // Function to validate matrix inputs
    function validateInput(input) {
        const value = input.value.trim();

        // Check for fraction format (e.g., "1/2")
        if (value.includes('/')) {
            const parts = value.split('/');
            if (parts.length !== 2 || isNaN(parts[0]) || isNaN(parts[1]) || parseFloat(parts[1]) === 0) {
                markInvalid(input, 'Invalid fraction format');
                return false;
            }
            return true;
        }

        // Check for numeric value
        if (isNaN(value) || parseFloat(value) <= 0) {
            markInvalid(input, 'Must be a positive number');
            return false;
        }

        // Valid input
        input.classList.remove('invalid');
        const errorMsg = input.parentNode.querySelector('.input-error');
        if (errorMsg) {
            errorMsg.remove();
        }
        return true;
    }

    // Function to mark an input as invalid
    function markInvalid(input, message) {
        input.classList.add('invalid');

        // Add error message if not already present
        let errorMsg = input.parentNode.querySelector('.input-error');
        if (!errorMsg) {
            errorMsg = document.createElement('div');
            errorMsg.className = 'input-error';
            input.parentNode.appendChild(errorMsg);
        }
        errorMsg.textContent = message;
    }
});
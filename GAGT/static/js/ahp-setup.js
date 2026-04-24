document.addEventListener('DOMContentLoaded', function() {
    // Handle adding new standards
    const addStandardBtn = document.getElementById('add-standard');
    const standardsContainer = document.getElementById('standards-container');

    if (addStandardBtn && standardsContainer) {
        addStandardBtn.addEventListener('click', function() {
            const standardItem = document.createElement('div');
            standardItem.className = 'standard-item';
            standardItem.innerHTML = `
                <input type="text" placeholder="Standard">
                <button type="button" class="remove-btn"><i class="fas fa-times"></i></button>
            `;
            standardsContainer.appendChild(standardItem);

            // Setup remove button for new standard
            const removeBtn = standardItem.querySelector('.remove-btn');
            removeBtn.addEventListener('click', function() {
                standardItem.remove();
                updateIndicatorGroups();
            });

            // Update indicator groups when a new standard is added
            updateIndicatorGroups();
        });
    }

    // Setup existing remove buttons for standards
    const standardRemoveBtns = standardsContainer?.querySelectorAll('.remove-btn');
    if (standardRemoveBtns) {
        standardRemoveBtns.forEach(btn => {
            btn.addEventListener('click', function() {
                btn.closest('.standard-item').remove();
                updateIndicatorGroups();
            });
        });
    }

    // Handle adding new indicators
    const indicatorsContainer = document.getElementById('indicators-container');

    if (indicatorsContainer) {
        // Setup existing add indicator buttons
        const addIndicatorBtns = indicatorsContainer.querySelectorAll('.add-indicator');
        addIndicatorBtns.forEach(btn => {
            btn.addEventListener('click', function() {
                const indicatorGroup = btn.closest('.indicator-group');
                const indicatorsList = indicatorGroup.querySelector('.indicators-list');

                const indicatorItem = document.createElement('div');
                indicatorItem.className = 'indicator-item';
                indicatorItem.innerHTML = `
                    <input type="text" placeholder="Indicator">
                    <button type="button" class="remove-btn"><i class="fas fa-times"></i></button>
                `;
                indicatorsList.appendChild(indicatorItem);

                // Setup remove button for new indicator
                const removeBtn = indicatorItem.querySelector('.remove-btn');
                removeBtn.addEventListener('click', function() {
                    indicatorItem.remove();
                });
            });
        });

        // Setup existing remove buttons for indicators
        const indicatorRemoveBtns = indicatorsContainer.querySelectorAll('.indicator-item .remove-btn');
        indicatorRemoveBtns.forEach(btn => {
            btn.addEventListener('click', function() {
                btn.closest('.indicator-item').remove();
            });
        });
    }

    // Function to update indicator groups based on standards
    function updateIndicatorGroups() {
        const standards = [];
        const standardInputs = standardsContainer.querySelectorAll('input[type="text"]');
        standardInputs.forEach(input => {
            if (input.value.trim() !== '') {
                standards.push(input.value);
            } else {
                standards.push('Standard ' + (standards.length + 1));
            }
        });

        // Get current indicator groups
        const currentGroups = {};
        const indicatorGroups = indicatorsContainer.querySelectorAll('.indicator-group');
        indicatorGroups.forEach(group => {
            const standard = group.getAttribute('data-standard');
            const indicators = [];
            const indicatorInputs = group.querySelectorAll('.indicator-item input[type="text"]');
            indicatorInputs.forEach(input => {
                indicators.push(input.value);
            });
            currentGroups[standard] = indicators;
        });

        // Clear indicators container
        indicatorsContainer.innerHTML = '';

        // Recreate indicator groups based on current standards
        standards.forEach(standard => {
            const indicatorGroup = document.createElement('div');
            indicatorGroup.className = 'indicator-group';
            indicatorGroup.setAttribute('data-standard', standard);

            indicatorGroup.innerHTML = `
                <h5>${standard} Indicators</h5>
                <div class="indicators-list"></div>
                <button type="button" class="add-indicator btn-small"><i class="fas fa-plus"></i> Add Indicator</button>
            `;

            indicatorsContainer.appendChild(indicatorGroup);

            // Add existing indicators if available
            const indicatorsList = indicatorGroup.querySelector('.indicators-list');
            if (currentGroups[standard]) {
                currentGroups[standard].forEach(indicator => {
                    const indicatorItem = document.createElement('div');
                    indicatorItem.className = 'indicator-item';
                    indicatorItem.innerHTML = `
                        <input type="text" value="${indicator}" placeholder="Indicator">
                        <button type="button" class="remove-btn"><i class="fas fa-times"></i></button>
                    `;
                    indicatorsList.appendChild(indicatorItem);

                    // Setup remove button
                    const removeBtn = indicatorItem.querySelector('.remove-btn');
                    removeBtn.addEventListener('click', function() {
                        indicatorItem.remove();
                    });
                });
            } else {
                // Add default indicators if none exist
                for (let i = 0; i < 3; i++) {
                    const indicatorItem = document.createElement('div');
                    indicatorItem.className = 'indicator-item';
                    indicatorItem.innerHTML = `
                        <input type="text" placeholder="Indicator">
                        <button type="button" class="remove-btn"><i class="fas fa-times"></i></button>
                    `;
                    indicatorsList.appendChild(indicatorItem);

                    // Setup remove button
                    const removeBtn = indicatorItem.querySelector('.remove-btn');
                    removeBtn.addEventListener('click', function() {
                        indicatorItem.remove();
                    });
                }
            }

            // Setup add indicator button
            const addIndicatorBtn = indicatorGroup.querySelector('.add-indicator');
            addIndicatorBtn.addEventListener('click', function() {
                const indicatorItem = document.createElement('div');
                indicatorItem.className = 'indicator-item';
                indicatorItem.innerHTML = `
                    <input type="text" placeholder="Indicator">
                    <button type="button" class="remove-btn"><i class="fas fa-times"></i></button>
                `;
                indicatorsList.appendChild(indicatorItem);

                // Setup remove button
                const removeBtn = indicatorItem.querySelector('.remove-btn');
                removeBtn.addEventListener('click', function() {
                    indicatorItem.remove();
                });
            });
        });
    }

    // Handle save structure button
    const saveStructureBtn = document.getElementById('save-structure');
    if (saveStructureBtn) {
        saveStructureBtn.addEventListener('click', function() {
            // Collect target
            const targetInput = document.getElementById('target-level');
            const target = targetInput.value.trim() || 'Product Design';

            // Collect standards
            const standards = [];
            const standardInputs = standardsContainer.querySelectorAll('input[type="text"]');
            standardInputs.forEach(input => {
                if (input.value.trim() !== '') {
                    standards.push(input.value.trim());
                }
            });

            // Collect indicators
            const indicators = {};
            const indicatorGroups = indicatorsContainer.querySelectorAll('.indicator-group');
            indicatorGroups.forEach(group => {
                const standard = group.getAttribute('data-standard');
                const standardIndicators = [];
                const indicatorInputs = group.querySelectorAll('.indicator-item input[type="text"]');
                indicatorInputs.forEach(input => {
                    if (input.value.trim() !== '') {
                        standardIndicators.push(input.value.trim());
                    }
                });
                if (standardIndicators.length > 0) {
                    indicators[standard] = standardIndicators;
                }
            });

            // Create structure object
            const structure = {
                target: target,
                standards: standards,
                indicators: indicators
            };

            // Save structure to server
            fetch('/update-ahp-structure', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(structure),
            })
            .then(response => response.json())
            .then(data => {
                if (data.status === 'success') {
                    // Show success message
                    const message = document.createElement('div');
                    message.className = 'success-message';
                    message.textContent = 'Structure saved successfully';
                    saveStructureBtn.parentNode.insertBefore(message, saveStructureBtn.nextSibling);

                    // Remove message after 3 seconds
                    setTimeout(() => {
                        message.remove();
                    }, 3000);
                }
            })
            .catch(error => {
                console.error('Error saving structure:', error);
            });
        });
    }

    // Handle proceed to evaluation button
    const proceedBtn = document.getElementById('proceed-to-evaluation');
    if (proceedBtn) {
        proceedBtn.addEventListener('click', function() {
            // Save structure first, then redirect
            saveStructureBtn.click();

            // Redirect after a short delay to allow save to complete
            setTimeout(() => {
                window.location.href = '/expert-evaluation';
            }, 500);
        });
    }
});
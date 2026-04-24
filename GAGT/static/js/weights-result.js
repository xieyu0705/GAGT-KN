document.addEventListener('DOMContentLoaded', function() {
    // Apply visual enhancements to weight bars
    const weightBars = document.querySelectorAll('.weight-bar');

    weightBars.forEach(bar => {
        // Get the width from the inline style (e.g., "47.24%")
        const widthStr = bar.style.width;
        if (widthStr) {
            // Extract numeric value
            const widthVal = parseFloat(widthStr);

            // Apply color based on weight value
            if (widthVal > 40) {
                bar.classList.add('high-weight');
            } else if (widthVal > 20) {
                bar.classList.add('medium-weight');
            } else {
                bar.classList.add('low-weight');
            }

            // Animate the weight bars
            setTimeout(() => {
                bar.style.width = '0%';
                setTimeout(() => {
                    bar.style.transition = 'width 1s ease-out';
                    bar.style.width = widthStr;
                }, 50);
            }, 100);
        }
    });

    // Handle proceed to concept design button
    const goToConceptBtn = document.getElementById('go-to-concept-design');
    if (goToConceptBtn) {
        goToConceptBtn.addEventListener('click', function() {
            window.location.href = '/concept-design';
        });
    }

    // Add tooltips to weight bars
    const weightBarContainers = document.querySelectorAll('.weight-bar-container');

    weightBarContainers.forEach(container => {
        const weightBar = container.querySelector('.weight-bar');
        const widthStr = weightBar?.style.width;

        if (widthStr) {
            container.setAttribute('title', `Relative importance: ${widthStr}`);

            // Add mouse hover effect
            container.addEventListener('mouseenter', function() {
                const weightValue = container.closest('tr').querySelector('td:nth-child(2)').textContent;

                const tooltip = document.createElement('div');
                tooltip.className = 'weight-tooltip';
                tooltip.textContent = weightValue;

                container.appendChild(tooltip);
            });

            container.addEventListener('mouseleave', function() {
                const tooltip = container.querySelector('.weight-tooltip');
                if (tooltip) {
                    tooltip.remove();
                }
            });
        }
    });

    // Add section collapse functionality
    const sectionHeaders = document.querySelectorAll('.result-section h4');

    sectionHeaders.forEach(header => {
        header.addEventListener('click', function() {
            const section = this.closest('.result-section');
            section.classList.toggle('collapsed');

            if (section.classList.contains('collapsed')) {
                // Save state to session storage
                const sectionId = section.querySelector('h4').textContent.trim();
                sessionStorage.setItem(`section_${sectionId}`, 'collapsed');
            } else {
                // Remove state from session storage
                const sectionId = section.querySelector('h4').textContent.trim();
                sessionStorage.removeItem(`section_${sectionId}`);
            }
        });

        // Check if section should be collapsed based on session storage
        const section = header.closest('.result-section');
        const sectionId = header.textContent.trim();
        if (sessionStorage.getItem(`section_${sectionId}`) === 'collapsed') {
            section.classList.add('collapsed');
        }
    });
});
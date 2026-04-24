document.addEventListener('DOMContentLoaded', function() {
    // File input handling
    const fileInput = document.getElementById('file-input');
    const fileForm = fileInput?.closest('form');
    
    if (fileInput) {
        fileInput.addEventListener('change', function() {
            if (fileInput.files.length > 0) {
                const fileName = fileInput.files[0].name;
                const fileSize = (fileInput.files[0].size / 1024).toFixed(2);
                
                // Remove old file info if exists
                const oldFileInfo = fileForm.querySelector('.file-info');
                if (oldFileInfo) {
                    oldFileInfo.remove();
                }
                
                // Create new file info
                const fileInfo = document.createElement('div');
                fileInfo.className = 'file-info';
                fileInfo.innerHTML = `<p><strong>${fileName}</strong> (${fileSize} KB) selected</p>`;
                
                // Insert before the button
                const submitButton = fileForm.querySelector('button[type="submit"]');
                fileForm.insertBefore(fileInfo, submitButton);
            }
        });
    }

    // DeepSeek API form handling
    const apiForm = document.querySelector('form[action*="deepseek-api"]');
    const apiKeyInput = document.getElementById('api-key');
    const promptInput = document.getElementById('prompt');
    
    if (apiForm) {
        apiForm.addEventListener('submit', function(e) {
            if (promptInput && promptInput.value.trim() === '') {
                e.preventDefault();
                promptInput.classList.add('error');
                
                // Show error message
                let errorMsg = promptInput.parentNode.querySelector('.error-message');
                if (!errorMsg) {
                    errorMsg = document.createElement('div');
                    errorMsg.className = 'error-message';
                    errorMsg.textContent = 'Please enter a prompt';
                    promptInput.parentNode.appendChild(errorMsg);
                }
            }
        });

        // Remove error class when user starts typing
        if (promptInput) {
            promptInput.addEventListener('input', function() {
                promptInput.classList.remove('error');
                const errorMsg = promptInput.parentNode.querySelector('.error-message');
                if (errorMsg) {
                    errorMsg.remove();
                }
            });
        }
    }

    // Manual input form handling
    const manualForm = document.querySelector('form[action*="manual-input"]');
    const textInput = document.getElementById('text-input');
    
    if (manualForm) {
        manualForm.addEventListener('submit', function(e) {
            if (textInput && textInput.value.trim() === '') {
                e.preventDefault();
                textInput.classList.add('error');
                
                // Show error message
                let errorMsg = textInput.parentNode.querySelector('.error-message');
                if (!errorMsg) {
                    errorMsg = document.createElement('div');
                    errorMsg.className = 'error-message';
                    errorMsg.textContent = 'Please enter your requirements';
                    textInput.parentNode.appendChild(errorMsg);
                }
            }
        });

        // Remove error class when user starts typing
        if (textInput) {
            textInput.addEventListener('input', function() {
                textInput.classList.remove('error');
                const errorMsg = textInput.parentNode.querySelector('.error-message');
                if (errorMsg) {
                    errorMsg.remove();
                }
            });
        }
    }

    // Workflow steps visual effects
    const workflowSteps = document.querySelectorAll('.workflow-step');
    
    workflowSteps.forEach(step => {
        step.addEventListener('mouseenter', function() {
            if (!step.classList.contains('active') && !step.classList.contains('completed')) {
                step.classList.add('hover');
            }
        });
        
        step.addEventListener('mouseleave', function() {
            step.classList.remove('hover');
        });
    });

    // Handle feature highlighting
    const inputMethods = document.querySelectorAll('.input-method');
    
    inputMethods.forEach(method => {
        method.addEventListener('mouseenter', function() {
            method.classList.add('highlight');
        });
        
        method.addEventListener('mouseleave', function() {
            method.classList.remove('highlight');
        });
    });
});
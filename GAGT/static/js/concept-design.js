document.addEventListener('DOMContentLoaded', function() {
    // Handle copy prompt button
    const copyPromptBtn = document.getElementById('copy-prompt');
    const promptText = document.getElementById('prompt-text');

    if (copyPromptBtn && promptText) {
        copyPromptBtn.addEventListener('click', function() {
            // Create a temporary textarea element to copy the text
            const textarea = document.createElement('textarea');
            textarea.value = promptText.textContent;
            document.body.appendChild(textarea);
            textarea.select();
            document.execCommand('copy');
            document.body.removeChild(textarea);

            // Show success message
            const originalText = copyPromptBtn.innerHTML;
            copyPromptBtn.innerHTML = '<i class="fas fa-check"></i> Copied!';

            // Reset button after 2 seconds
            setTimeout(() => {
                copyPromptBtn.innerHTML = originalText;
            }, 2000);
        });
    }

    // Handle direct Midjourney API integration (mock functionality)
    const generateDirectBtn = document.getElementById('generate-direct');
    const apiKeyInput = document.getElementById('midjourney-api-key');

    if (generateDirectBtn && apiKeyInput) {
        generateDirectBtn.addEventListener('click', function() {
            if (!apiKeyInput.value.trim()) {
                // Show error for missing API key
                apiKeyInput.classList.add('error');

                // Create error message if not exists
                let errorMsg = apiKeyInput.parentNode.querySelector('.error-message');
                if (!errorMsg) {
                    errorMsg = document.createElement('div');
                    errorMsg.className = 'error-message';
                    errorMsg.textContent = 'API key is required';
                    apiKeyInput.parentNode.appendChild(errorMsg);
                }
                return;
            }

            // Show loading state
            generateDirectBtn.disabled = true;
            generateDirectBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Generating...';

            // Simulate API call with timeout
            setTimeout(() => {
                generateDirectBtn.innerHTML = '<i class="fas fa-check"></i> Concepts Generated!';

                // Display mock images in concept gallery
                displayMockImages();

                // Enable proceed button
                document.getElementById('proceed-to-evaluation').disabled = false;
                document.querySelector('.action-info').style.display = 'none';

                // Reset button after 3 seconds
                setTimeout(() => {
                    generateDirectBtn.disabled = false;
                    generateDirectBtn.innerHTML = 'Generate Concepts';
                }, 3000);
            }, 3000);
        });

        // Remove error class when user starts typing
        apiKeyInput.addEventListener('input', function() {
            apiKeyInput.classList.remove('error');
            const errorMsg = apiKeyInput.parentNode.querySelector('.error-message');
            if (errorMsg) {
                errorMsg.remove();
            }
        });
    }

    // Handle image upload functionality
    const imageUploadArea = document.getElementById('image-upload-area');
    const imageUploadInput = document.getElementById('image-upload');
    const browseFilesBtn = document.getElementById('browse-files');

    if (imageUploadArea && imageUploadInput && browseFilesBtn) {
        // Browse files button click
        browseFilesBtn.addEventListener('click', function(e) {
            e.preventDefault();
            imageUploadInput.click();
        });

        // File input change
        imageUploadInput.addEventListener('change', function() {
            if (this.files.length > 0) {
                handleUploadedFiles(this.files);
            }
        });

        // Drag and drop functionality
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            imageUploadArea.addEventListener(eventName, preventDefaults, false);
        });

        function preventDefaults(e) {
            e.preventDefault();
            e.stopPropagation();
        }

        // Highlight drop area when file is dragged over
        ['dragenter', 'dragover'].forEach(eventName => {
            imageUploadArea.addEventListener(eventName, highlight, false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            imageUploadArea.addEventListener(eventName, unhighlight, false);
        });

        function highlight() {
            imageUploadArea.classList.add('highlight');
        }

        function unhighlight() {
            imageUploadArea.classList.remove('highlight');
        }

        // Handle dropped files
        imageUploadArea.addEventListener('drop', function(e) {
            const dt = e.dataTransfer;
            const files = dt.files;
            handleUploadedFiles(files);
        });
    }

    // Function to handle uploaded files
    function handleUploadedFiles(files) {
        // Check if files are images
        const imageFiles = Array.from(files).filter(file => file.type.startsWith('image/'));

        if (imageFiles.length === 0) {
            alert('Please upload image files only.');
            return;
        }

        // Clear existing placeholders
        const conceptGallery = document.querySelector('.concept-gallery');
        conceptGallery.innerHTML = '';

        // Display uploaded images
        imageFiles.forEach((file, index) => {
            // Create image element
            const reader = new FileReader();
            reader.onload = function(e) {
                const conceptItem = document.createElement('div');
                conceptItem.className = 'concept-item';

                conceptItem.innerHTML = `
                    <div class="concept-image">
                        <img src="${e.target.result}" alt="Design Concept ${index + 1}">
                        <div class="concept-overlay">
                            <div class="concept-actions">
                                <button class="delete-concept"><i class="fas fa-trash"></i></button>
                            </div>
                        </div>
                    </div>
                    <div class="concept-info">
                        <span class="concept-name">Design Concept ${index + 1}</span>
                    </div>
                `;

                conceptGallery.appendChild(conceptItem);

                // Setup delete button
                const deleteBtn = conceptItem.querySelector('.delete-concept');
                deleteBtn.addEventListener('click', function() {
                    conceptItem.remove();

                    // Check if any concepts remain
                    updateProceedButton();
                });
            };
            reader.readAsDataURL(file);
        });

        // Show success message
        const successMsg = document.createElement('div');
        successMsg.className = 'success-message';
        successMsg.textContent = `${imageFiles.length} images uploaded successfully`;
        imageUploadArea.parentNode.appendChild(successMsg);

        // Remove message after 3 seconds
        setTimeout(() => {
            successMsg.remove();
        }, 3000);

        // Enable proceed button
        document.getElementById('proceed-to-evaluation').disabled = false;
        document.querySelector('.action-info').style.display = 'none';
    }

    // Function to display mock images
    function displayMockImages() {
        const conceptGallery = document.querySelector('.concept-gallery');
        conceptGallery.innerHTML = '';

        // Mock design concepts
        const mockConcepts = [
            { name: 'Design Concept 1', image: '/static/images/placeholder1.jpg' },
            { name: 'Design Concept 2', image: '/static/images/placeholder2.jpg' },
            { name: 'Design Concept 3', image: '/static/images/placeholder3.jpg' }
        ];

        // Create concept items
        mockConcepts.forEach(concept => {
            const conceptItem = document.createElement('div');
            conceptItem.className = 'concept-item';

            conceptItem.innerHTML = `
                <div class="concept-image">
                    <img src="${concept.image}" alt="${concept.name}">
                    <div class="concept-overlay">
                        <div class="concept-actions">
                            <button class="delete-concept"><i class="fas fa-trash"></i></button>
                        </div>
                    </div>
                </div>
                <div class="concept-info">
                    <span class="concept-name">${concept.name}</span>
                </div>
            `;

            conceptGallery.appendChild(conceptItem);

            // Setup delete button
            const deleteBtn = conceptItem.querySelector('.delete-concept');
            deleteBtn.addEventListener('click', function() {
                conceptItem.remove();

                // Check if any concepts remain
                updateProceedButton();
            });
        });
    }

    // Function to update proceed button state
    function updateProceedButton() {
        const conceptItems = document.querySelectorAll('.concept-item');
        const proceedBtn = document.getElementById('proceed-to-evaluation');
        const actionInfo = document.querySelector('.action-info');

        if (conceptItems.length > 0) {
            proceedBtn.disabled = false;
            actionInfo.style.display = 'none';
        } else {
            proceedBtn.disabled = true;
            actionInfo.style.display = 'block';
        }
    }

    // Handle proceed to evaluation button
    const proceedToEvalBtn = document.getElementById('proceed-to-evaluation');
    if (proceedToEvalBtn) {
        proceedToEvalBtn.addEventListener('click', function() {
            window.location.href = '/image-evaluation';
        });
    }
});
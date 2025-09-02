jQuery(document).ready(function($) {
    $('#tattoo-generator-form').on('submit', function(e) {
        e.preventDefault(); // Prevent default form submission

        const promptText = $('#prompt').val();
        const resultContainer = $('#tattoo-result-container');
        const submitButton = $(this).find('input[type="submit"]');

        if (!promptText) {
            alert('Por favor, describe el tatuaje que quieres.');
            return;
        }

        // --- UI Updates: Loading state ---
        resultContainer.html('<p>Generando tu tatuaje... Esto puede tardar un momento.</p>');
        submitButton.prop('disabled', true);

        // --- API Call ---
        // We will implement the backend for this soon.
        const backendUrl = 'http://localhost:5000/generate-tattoo';

        fetch(backendUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ prompt: promptText }),
        })
        .then(response => {
            if (!response.ok) {
                // If response is not ok, throw an error to be caught by .catch
                return response.json().then(err => { throw new Error(err.error || 'Ocurrió un error en el servidor.') });
            }
            return response.json();
        })
        .then(data => {
            // --- UI Updates: Success ---
            // Assuming the backend returns { "image_url": "path/to/image.png" }
            if (data.image_url) {
                resultContainer.html(`<img src="${data.image_url}" alt="Tatuaje generado" style="max-width: 100%;" />`);
            } else {
                 throw new Error('La respuesta del servidor no contenía una URL de imagen.');
            }
        })
        .catch(error => {
            // --- UI Updates: Error ---
            console.error('Error:', error);
            resultContainer.html(`<p style="color: red;">Error: ${error.message}</p>`);
        })
        .finally(() => {
            // --- UI Updates: Reset button ---
            submitButton.prop('disabled', false);
        });
    });

    // --- Gallery Logic ---
    const galleryContainer = $('#tattoo-gallery-container');
    if (galleryContainer.length) {
        loadGallery();
    }

    function loadGallery() {
        const grid = galleryContainer.find('.gallery-grid');
        grid.html('<p>Cargando galería...</p>');

        const backendUrl = 'http://localhost:5000/get-gallery-images';

        fetch(backendUrl)
            .then(response => {
                if (!response.ok) {
                    throw new Error('No se pudo cargar la galería.');
                }
                return response.json();
            })
            .then(data => {
                grid.empty(); // Clear loading message
                if (data.length === 0) {
                    grid.html('<p>Aún no se han generado tatuajes. ¡Sé el primero!</p>');
                    return;
                }
                data.forEach(tattoo => {
                    const galleryItemHTML = `
                        <div class="gallery-item">
                            <img src="${tattoo.image_url}" alt="${tattoo.prompt}" loading="lazy">
                            <p class="prompt-text">"${tattoo.prompt}"</p>
                            <button class="try-on-btn">Probar</button>
                            <div class="try-on-form" style="display: none;">
                                <input type="file" class="body-photo-input" accept="image/*">
                                <button class="upload-try-on-btn">Subir y Aplicar</button>
                                <div class="try-on-result"></div>
                            </div>
                        </div>
                    `;
                    const galleryItem = $(galleryItemHTML);

                    // --- Event Handlers for each item ---
                    galleryItem.find('.try-on-btn').on('click', function() {
                        $(this).next('.try-on-form').slideToggle();
                    });

                    galleryItem.find('.upload-try-on-btn').on('click', function() {
                        const form = $(this).closest('.try-on-form');
                        const resultContainer = form.find('.try-on-result');
                        const fileInput = form.find('.body-photo-input')[0];
                        const tattooImageUrl = galleryItem.find('img').attr('src');

                        if (fileInput.files.length === 0) {
                            alert('Por favor, selecciona una foto de tu cuerpo.');
                            return;
                        }

                        const formData = new FormData();
                        formData.append('tattoo_image_url', tattooImageUrl);
                        formData.append('body_photo', fileInput.files[0]);

                        resultContainer.html('<p>Aplicando tatuaje... Esto puede tardar más.</p>');

                        fetch('http://localhost:5000/virtual-try-on', {
                            method: 'POST',
                            body: formData,
                        })
                        .then(response => response.json())
                        .then(data => {
                            if (data.error) {
                                throw new Error(data.error);
                            }
                            resultContainer.html(`<p>Resultado:</p><img src="${data.image_url}" alt="Tatuaje aplicado" style="max-width: 100%;">`);
                        })
                        .catch(error => {
                            resultContainer.html(`<p style="color: red;">Error: ${error.message}</p>`);
                        });
                    });

                    grid.append(galleryItem);
                });
            })
            .catch(error => {
                console.error('Error loading gallery:', error);
                grid.html(`<p style="color: red;">${error.message}</p>`);
            });
    }
});

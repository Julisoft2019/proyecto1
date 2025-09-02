<?php
/**
 * Plugin Name:       AI Tattoo Generator
 * Description:       A plugin that allows users to generate tattoo designs using AI and preview them.
 * Version:           1.0.0
 * Author:            Jules AI Assistant
 * License:           GPL-2.0-or-later
 * License URI:       https://www.gnu.org/licenses/gpl-2.0.html
 * Text Domain:       tattoo-ai-generator
 */

// If this file is called directly, abort.
if ( ! defined( 'WPINC' ) ) {
    die;
}

// Plugin code will go here.

/**
 * Enqueue scripts and styles.
 */
function tattoo_ai_generator_scripts() {
    // Enqueue our stylesheet.
    wp_enqueue_style(
        'tattoo-ai-generator-css',
        plugin_dir_url( __FILE__ ) . 'css/main.css',
        array(),
        '1.0.0'
    );

    // Enqueue our JavaScript file.
    wp_enqueue_script(
        'tattoo-ai-generator-js',
        plugin_dir_url( __FILE__ ) . 'js/main.js',
        array( 'jquery' ), // Dependency
        '1.0.0',
        true // Load in footer
    );
}
add_action( 'wp_enqueue_scripts', 'tattoo_ai_generator_scripts' );


/**
 * Renders the tattoo generator form via a shortcode.
 *
 * @return string The HTML for the form.
 */
function tattoo_generator_form_shortcode() {
    // Start output buffering
    ob_start();
    ?>
    <div id="tattoo-generator-app">
        <h2>Generador de Tatuajes AI</h2>
        <form id="tattoo-generator-form">
            <label for="prompt">Describe el tatuaje que quieres:</label><br>
            <textarea id="prompt" name="prompt" rows="4" cols="50" required></textarea><br><br>

            <input type="submit" value="Generar Tatuaje">
        </form>
        <div id="tattoo-result-container" style="margin-top: 20px;">
            <!-- The generated image will appear here -->
        </div>
    </div>
    <?php
    // Return the buffered content
    return ob_get_clean();
}
add_shortcode( 'tattoo_generator_form', 'tattoo_generator_form_shortcode' );

/**
 * Renders the tattoo gallery via a shortcode.
 *
 * @return string The HTML for the gallery container.
 */
function tattoo_gallery_shortcode() {
    return '<div id="tattoo-gallery-container"><h2>Galería de Tatuajes</h2><div class="gallery-grid"></div></div>';
}
add_shortcode( 'tattoo_gallery', 'tattoo_gallery_shortcode' );

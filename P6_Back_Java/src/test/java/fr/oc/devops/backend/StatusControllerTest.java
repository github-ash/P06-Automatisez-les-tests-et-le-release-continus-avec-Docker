package fr.oc.devops.backend;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.test.web.servlet.MockMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(StatusController.class)
class StatusControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @Test
    void rootEndpointReportsServiceStatus() throws Exception {
        mockMvc.perform(get("/"))
                .andExpect(status().isOk())
                .andExpect(content().json("{\"status\":\"UP\"}"));
    }

    @Test
    void allowsLocalFrontendToReadStatus() throws Exception {
        // Le frontend Docker peut lire l'état grâce à l'en-tête CORS.
        mockMvc.perform(get("/").with(request -> {
                    // L'API écoute sur 8080, contrairement au frontend sur le port 80.
                    request.setServerPort(8080);
                    return request;
                }).header("Origin", "http://localhost"))
                .andExpect(status().isOk())
                .andExpect(header().string("Access-Control-Allow-Origin", "http://localhost"));
    }

    @Test
    void allowsLocalDevelopmentServerToReadStatus() throws Exception {
        // Le serveur Angular de développement est autorisé sur le port 4200.
        mockMvc.perform(get("/").header("Origin", "http://localhost:4200"))
                .andExpect(status().isOk())
                .andExpect(header().string("Access-Control-Allow-Origin", "http://localhost:4200"));
    }

    @Test
    void rejectsOtherBrowserOrigins() throws Exception {
        // Une origine extérieure ne reçoit pas l'autorisation CORS.
        mockMvc.perform(get("/").header("Origin", "https://example.com"))
                .andExpect(status().isForbidden());
    }
}

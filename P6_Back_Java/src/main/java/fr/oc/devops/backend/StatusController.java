package fr.oc.devops.backend;

import java.util.Map;
import org.springframework.web.bind.annotation.CrossOrigin;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class StatusController {

    // Autorise uniquement les frontends locaux à lire cet état depuis leur navigateur.
    @CrossOrigin(origins = {"http://localhost", "http://localhost:4200"})
    @GetMapping("/")
    public Map<String, String> status() {
        // Ce contrôle indique que l'API répond, pas que toutes ses fonctionnalités existent.
        return Map.of("status", "UP");
    }
}

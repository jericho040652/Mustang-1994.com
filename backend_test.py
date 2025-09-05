#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for Mobile Games Hub
Tests all API endpoints and verifies game generation system
"""

import requests
import json
import base64
import time
from typing import Dict, List, Any
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv('/app/frontend/.env')

# Get backend URL from environment
BACKEND_URL = os.getenv('EXPO_PUBLIC_BACKEND_URL', 'https://gamevault-mobile.preview.emergentagent.com')
API_BASE_URL = f"{BACKEND_URL}/api"

print(f"Testing backend API at: {API_BASE_URL}")

class GameHubTester:
    def __init__(self):
        self.session = requests.Session()
        self.test_results = {
            'passed': 0,
            'failed': 0,
            'errors': []
        }
        
    def log_result(self, test_name: str, success: bool, message: str = ""):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name}")
        if message:
            print(f"   {message}")
        
        if success:
            self.test_results['passed'] += 1
        else:
            self.test_results['failed'] += 1
            self.test_results['errors'].append(f"{test_name}: {message}")
    
    def test_root_endpoint(self):
        """Test GET /api/ endpoint"""
        try:
            response = self.session.get(f"{API_BASE_URL}/")
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "Mobile Games Hub API" in data["message"]:
                    self.log_result("Root endpoint", True, f"Response: {data}")
                    return True
                else:
                    self.log_result("Root endpoint", False, f"Unexpected response: {data}")
                    return False
            else:
                self.log_result("Root endpoint", False, f"Status code: {response.status_code}")
                return False
        except Exception as e:
            self.log_result("Root endpoint", False, f"Exception: {str(e)}")
            return False
    
    def test_initialize_games(self):
        """Test POST /api/initialize-games endpoint"""
        try:
            response = self.session.post(f"{API_BASE_URL}/initialize-games")
            if response.status_code == 200:
                data = response.json()
                if "message" in data:
                    if "already initialized" in data["message"]:
                        self.log_result("Initialize games", True, f"Games already exist: {data['message']}")
                        return True
                    elif "Initialized" in data["message"] and "1000" in data["message"]:
                        self.log_result("Initialize games", True, f"Successfully initialized: {data['message']}")
                        return True
                    else:
                        self.log_result("Initialize games", False, f"Unexpected message: {data['message']}")
                        return False
                else:
                    self.log_result("Initialize games", False, f"No message in response: {data}")
                    return False
            else:
                self.log_result("Initialize games", False, f"Status code: {response.status_code}")
                return False
        except Exception as e:
            self.log_result("Initialize games", False, f"Exception: {str(e)}")
            return False
    
    def test_get_games(self):
        """Test GET /api/games endpoint"""
        try:
            # Test basic games fetch
            response = self.session.get(f"{API_BASE_URL}/games")
            if response.status_code != 200:
                self.log_result("Get games", False, f"Status code: {response.status_code}")
                return False
            
            games = response.json()
            if not isinstance(games, list):
                self.log_result("Get games", False, "Response is not a list")
                return False
            
            if len(games) == 0:
                self.log_result("Get games", False, "No games returned")
                return False
            
            # Verify game structure
            game = games[0]
            required_fields = ['id', 'name', 'category', 'description', 'icon', 'game_type', 'difficulty', 'config']
            missing_fields = [field for field in required_fields if field not in game]
            
            if missing_fields:
                self.log_result("Get games", False, f"Missing fields: {missing_fields}")
                return False
            
            # Verify icon is base64 encoded SVG
            if not game['icon'].startswith('data:image/svg+xml;base64,'):
                self.log_result("Get games", False, "Icon is not base64 encoded SVG")
                return False
            
            # Try to decode the base64 icon
            try:
                icon_data = game['icon'].split(',')[1]
                decoded_svg = base64.b64decode(icon_data).decode('utf-8')
                if '<svg' not in decoded_svg:
                    self.log_result("Get games", False, "Decoded icon is not valid SVG")
                    return False
            except Exception as e:
                self.log_result("Get games", False, f"Failed to decode icon: {str(e)}")
                return False
            
            self.log_result("Get games", True, f"Retrieved {len(games)} games with valid structure")
            return True
            
        except Exception as e:
            self.log_result("Get games", False, f"Exception: {str(e)}")
            return False
    
    def test_game_filtering(self):
        """Test game filtering by category and type"""
        try:
            # Test category filtering
            categories = ["Memory", "Puzzle", "Arcade", "Word", "Math", "Strategy", "Card"]
            
            for category in categories:
                response = self.session.get(f"{API_BASE_URL}/games", params={"category": category})
                if response.status_code != 200:
                    self.log_result(f"Filter by category {category}", False, f"Status code: {response.status_code}")
                    continue
                
                games = response.json()
                if not games:
                    self.log_result(f"Filter by category {category}", False, "No games found for category")
                    continue
                
                # Verify all games belong to the category
                wrong_category = [g for g in games if g['category'] != category]
                if wrong_category:
                    self.log_result(f"Filter by category {category}", False, f"Found {len(wrong_category)} games with wrong category")
                    continue
                
                self.log_result(f"Filter by category {category}", True, f"Found {len(games)} games")
            
            # Test game_type filtering
            game_types = ["memory", "puzzle", "arcade", "word", "math", "strategy", "card"]
            
            for game_type in game_types:
                response = self.session.get(f"{API_BASE_URL}/games", params={"game_type": game_type})
                if response.status_code != 200:
                    self.log_result(f"Filter by type {game_type}", False, f"Status code: {response.status_code}")
                    continue
                
                games = response.json()
                if not games:
                    self.log_result(f"Filter by type {game_type}", False, "No games found for type")
                    continue
                
                # Verify all games belong to the type
                wrong_type = [g for g in games if g['game_type'] != game_type]
                if wrong_type:
                    self.log_result(f"Filter by type {game_type}", False, f"Found {len(wrong_type)} games with wrong type")
                    continue
                
                self.log_result(f"Filter by type {game_type}", True, f"Found {len(games)} games")
            
            return True
            
        except Exception as e:
            self.log_result("Game filtering", False, f"Exception: {str(e)}")
            return False
    
    def test_specific_game(self):
        """Test GET /api/games/{game_id} endpoint"""
        try:
            # First get a game ID
            response = self.session.get(f"{API_BASE_URL}/games", params={"limit": 1})
            if response.status_code != 200:
                self.log_result("Get specific game", False, "Failed to get games list")
                return False
            
            games = response.json()
            if not games:
                self.log_result("Get specific game", False, "No games available")
                return False
            
            game_id = games[0]['id']
            
            # Test getting specific game
            response = self.session.get(f"{API_BASE_URL}/games/{game_id}")
            if response.status_code != 200:
                self.log_result("Get specific game", False, f"Status code: {response.status_code}")
                return False
            
            game = response.json()
            if game['id'] != game_id:
                self.log_result("Get specific game", False, "Returned game ID doesn't match")
                return False
            
            self.log_result("Get specific game", True, f"Retrieved game: {game['name']}")
            return True
            
        except Exception as e:
            self.log_result("Get specific game", False, f"Exception: {str(e)}")
            return False
    
    def test_create_game(self):
        """Test POST /api/games endpoint"""
        try:
            new_game = {
                "name": "Test Game",
                "category": "Test",
                "description": "A test game for API testing",
                "icon": "data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNjQiIGhlaWdodD0iNjQiPjxyZWN0IHdpZHRoPSI2NCIgaGVpZ2h0PSI2NCIgZmlsbD0iIzAwMCIvPjwvc3ZnPg==",
                "game_type": "test",
                "difficulty": "easy",
                "config": {"test": True}
            }
            
            response = self.session.post(f"{API_BASE_URL}/games", json=new_game)
            if response.status_code != 200:
                self.log_result("Create game", False, f"Status code: {response.status_code}")
                return False
            
            created_game = response.json()
            if created_game['name'] != new_game['name']:
                self.log_result("Create game", False, "Created game name doesn't match")
                return False
            
            if 'id' not in created_game:
                self.log_result("Create game", False, "Created game missing ID")
                return False
            
            self.log_result("Create game", True, f"Created game with ID: {created_game['id']}")
            return True
            
        except Exception as e:
            self.log_result("Create game", False, f"Exception: {str(e)}")
            return False
    
    def test_categories(self):
        """Test category endpoints"""
        try:
            # Test get categories
            response = self.session.get(f"{API_BASE_URL}/categories")
            if response.status_code != 200:
                self.log_result("Get categories", False, f"Status code: {response.status_code}")
                return False
            
            categories = response.json()
            self.log_result("Get categories", True, f"Retrieved {len(categories)} categories")
            
            # Test create category
            response = self.session.post(f"{API_BASE_URL}/categories", params={
                "name": "Test Category",
                "description": "A test category",
                "icon": "data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNjQiIGhlaWdodD0iNjQiPjxyZWN0IHdpZHRoPSI2NCIgaGVpZ2h0PSI2NCIgZmlsbD0iIzAwMCIvPjwvc3ZnPg=="
            })
            
            if response.status_code != 200:
                self.log_result("Create category", False, f"Status code: {response.status_code}")
                return False
            
            category = response.json()
            if category['name'] != "Test Category":
                self.log_result("Create category", False, "Created category name doesn't match")
                return False
            
            self.log_result("Create category", True, f"Created category: {category['name']}")
            return True
            
        except Exception as e:
            self.log_result("Categories", False, f"Exception: {str(e)}")
            return False
    
    def test_scoring_system(self):
        """Test scoring endpoints"""
        try:
            # First get a game ID
            response = self.session.get(f"{API_BASE_URL}/games", params={"limit": 1})
            if response.status_code != 200:
                self.log_result("Scoring system", False, "Failed to get games for scoring test")
                return False
            
            games = response.json()
            if not games:
                self.log_result("Scoring system", False, "No games available for scoring test")
                return False
            
            game_id = games[0]['id']
            
            # Test create score
            score_data = {
                "game_id": game_id,
                "player_name": "TestPlayer",
                "score": 1500,
                "level_reached": 10,
                "time_taken": 120
            }
            
            response = self.session.post(f"{API_BASE_URL}/scores", json=score_data)
            if response.status_code != 200:
                self.log_result("Create score", False, f"Status code: {response.status_code}")
                return False
            
            created_score = response.json()
            if created_score['score'] != score_data['score']:
                self.log_result("Create score", False, "Created score doesn't match")
                return False
            
            self.log_result("Create score", True, f"Created score: {created_score['score']}")
            
            # Test get game scores
            response = self.session.get(f"{API_BASE_URL}/scores/{game_id}")
            if response.status_code != 200:
                self.log_result("Get game scores", False, f"Status code: {response.status_code}")
                return False
            
            scores = response.json()
            self.log_result("Get game scores", True, f"Retrieved {len(scores)} scores for game")
            
            # Test leaderboard
            response = self.session.get(f"{API_BASE_URL}/leaderboard")
            if response.status_code != 200:
                self.log_result("Get leaderboard", False, f"Status code: {response.status_code}")
                return False
            
            leaderboard = response.json()
            self.log_result("Get leaderboard", True, f"Retrieved {len(leaderboard)} leaderboard entries")
            
            return True
            
        except Exception as e:
            self.log_result("Scoring system", False, f"Exception: {str(e)}")
            return False
    
    def test_statistics(self):
        """Test GET /api/stats endpoint"""
        try:
            response = self.session.get(f"{API_BASE_URL}/stats")
            if response.status_code != 200:
                self.log_result("Statistics", False, f"Status code: {response.status_code}")
                return False
            
            stats = response.json()
            required_fields = ['total_games', 'total_scores', 'total_categories', 'games_by_category', 'games_by_type']
            missing_fields = [field for field in required_fields if field not in stats]
            
            if missing_fields:
                self.log_result("Statistics", False, f"Missing fields: {missing_fields}")
                return False
            
            # Verify we have close to 1000 games
            total_games = stats['total_games']
            if total_games < 900:  # Allow some tolerance
                self.log_result("Statistics", False, f"Expected ~1000 games, got {total_games}")
                return False
            
            # Verify categories distribution
            games_by_category = stats['games_by_category']
            expected_categories = ["Memory", "Puzzle", "Arcade", "Word", "Math", "Strategy", "Card"]
            
            for category in expected_categories:
                if category not in games_by_category:
                    self.log_result("Statistics", False, f"Missing category: {category}")
                    return False
            
            self.log_result("Statistics", True, f"Total games: {total_games}, Categories: {len(games_by_category)}")
            return True
            
        except Exception as e:
            self.log_result("Statistics", False, f"Exception: {str(e)}")
            return False
    
    def test_icon_uniqueness(self):
        """Test that games have unique icons"""
        try:
            # Get a larger sample of games
            response = self.session.get(f"{API_BASE_URL}/games", params={"limit": 100})
            if response.status_code != 200:
                self.log_result("Icon uniqueness", False, f"Status code: {response.status_code}")
                return False
            
            games = response.json()
            if len(games) < 50:
                self.log_result("Icon uniqueness", False, f"Not enough games to test uniqueness: {len(games)}")
                return False
            
            icons = [game['icon'] for game in games]
            unique_icons = set(icons)
            
            # We expect most icons to be unique (allowing some duplicates for similar games)
            uniqueness_ratio = len(unique_icons) / len(icons)
            
            if uniqueness_ratio < 0.7:  # At least 70% should be unique
                self.log_result("Icon uniqueness", False, f"Low icon uniqueness: {uniqueness_ratio:.2%}")
                return False
            
            self.log_result("Icon uniqueness", True, f"Icon uniqueness: {uniqueness_ratio:.2%} ({len(unique_icons)}/{len(icons)})")
            return True
            
        except Exception as e:
            self.log_result("Icon uniqueness", False, f"Exception: {str(e)}")
            return False
    
    def run_all_tests(self):
        """Run all tests"""
        print("=" * 60)
        print("MOBILE GAMES HUB BACKEND API TESTING")
        print("=" * 60)
        
        tests = [
            self.test_root_endpoint,
            self.test_initialize_games,
            self.test_get_games,
            self.test_game_filtering,
            self.test_specific_game,
            self.test_create_game,
            self.test_categories,
            self.test_scoring_system,
            self.test_statistics,
            self.test_icon_uniqueness
        ]
        
        for test in tests:
            try:
                test()
            except Exception as e:
                self.log_result(test.__name__, False, f"Unexpected error: {str(e)}")
            print()  # Add spacing between tests
        
        # Print summary
        print("=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)
        print(f"✅ Passed: {self.test_results['passed']}")
        print(f"❌ Failed: {self.test_results['failed']}")
        print(f"📊 Success Rate: {self.test_results['passed']/(self.test_results['passed']+self.test_results['failed'])*100:.1f}%")
        
        if self.test_results['errors']:
            print("\n🚨 ERRORS:")
            for error in self.test_results['errors']:
                print(f"   • {error}")
        
        return self.test_results['failed'] == 0

if __name__ == "__main__":
    tester = GameHubTester()
    success = tester.run_all_tests()
    
    if success:
        print("\n🎉 ALL TESTS PASSED!")
    else:
        print(f"\n💥 {tester.test_results['failed']} TESTS FAILED!")
    
    exit(0 if success else 1)
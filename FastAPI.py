from fastapi import FastAPI

api = fastAPI()


@api.get('/')


def index():

    